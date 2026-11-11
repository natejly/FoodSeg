"""Paired statistics of the mask-evidence variants (S, HS, ALL) vs the new default (D) from per-item run outputs (stdlib + numpy, runs anywhere).

    python -m eval.real_defaults_stats OUTROOT CSVDIR [--analytic OUTROOT/analytic_2 ...] [--synth OUTROOT/synth_v4]
OUTROOT/<set>/<ref>_<variant>/A/orbit/<key>.json from scripts/bouchet/real_defaults_submit.sh (set mf3d|nvc|nvd|mf3dd|mf3dn5, ref r0|r1, variant D|S|HS|ALL,
perturbation runs p<d-3..d3|n1|n2>_<S|ALL> on mf3d).  Writes CSVDIR/stats.csv (one row per subset x ref x variant), items.csv (every scan x config),
worse.csv (items worse than D by > 2 pp), aux.csv (analytic / synth rows).
Per row: n (items present in all four variants of that subset+ref), median / mean APE, median / mean signed %, share APE < 5 %, worse / better than D by > 2 pp
(per item APE difference), paired bootstrap 95 % CI (10000 resamples over items, seed 0) of the median-APE difference and of the mean-signed-error difference vs D,
pose-refine acceptance (share of scans with refine.mode == "refine"), support-local fallback share (largest item of the scan, status startswith "fallback") and median
support lift dz (mm, 0 when fallback).  Truth: MF3D watertight mesh volume else vol_gt; NV-3D vol_gt (truth_src == "ref" scans dropped); MF3D bowls dropped.
"""
from __future__ import annotations

import argparse
import csv
import json
import zlib
from pathlib import Path

import numpy as np

P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
SCANS = {"mf3d": P / "data/metafood3d/e2e_scans", "nvc": P / "data/nv3d_e2e/scans", "nvd": P / "data/nv3d_e2e/scans_dd",
         "mf3dd": P / "resume_pose2/data/mf3d_dd", "mf3dn5": P / "resume_hull/data/mf3d_n5"}
VARS = ["D", "S", "HS", "ALL"]
NBOOT = 10000


def truth_of(kind: str, g: dict):
    if kind == "mf3d":
        if g.get("bowl"):
            return None
        return g["mesh_vol"] if g.get("watertight") else g["vol_gt"]
    return None if g.get("truth_src") == "ref" else g["vol_gt"]


def est_of(j: dict):
    """(sum of volume_ml over items with an envelope, largest item) or (None, None)."""
    its = [i for i in (j.get("result") or {}).get("items", []) if (i.get("volume_envelope_ml") or 0) > 0]
    if not its:
        return None, None
    return sum(i["volume_ml"] for i in its), max(its, key=lambda i: i["volume_envelope_ml"])


def load(d: Path, key: str):
    f = d / "A/orbit" / f"{key}.json"
    if not f.exists():
        return None
    j = json.loads(f.read_text())
    return None if "error" in j else j


def paired_stats(e: np.ndarray, ref: np.ndarray | None, rng_seed: int = 0) -> dict:
    """e, ref: signed errors (%) per item (same items)."""
    a = np.abs(e)
    r = {"n": len(e), "med_ape": float(np.median(a)), "mean_ape": float(a.mean()), "med_signed": float(np.median(e)), "mean_signed": float(e.mean()),
         "frac_u5": float((a < 5).mean())}
    if ref is not None:
        ar = np.abs(ref)
        d = a - ar
        rng = np.random.default_rng(rng_seed)
        ix = rng.integers(0, len(e), (NBOOT, len(e)))
        dm = np.median(a[ix], 1) - np.median(ar[ix], 1)
        ds = e[ix].mean(1) - ref[ix].mean(1)
        lo, hi = np.percentile(dm, [2.5, 97.5])
        slo, shi = np.percentile(ds, [2.5, 97.5])
        r.update(d_med_ape=float(np.median(a) - np.median(ar)), d_med_lo=float(lo), d_med_hi=float(hi), d_mean_signed=float(e.mean() - ref.mean()),
                 d_mean_signed_lo=float(slo), d_mean_signed_hi=float(shi), worse2=int((d > 2).sum()), better2=int((d < -2).sum()))
    return r


def subsets(kind: str, key: str, g: dict, held: set) -> list[str]:
    if kind == "mf3d" or kind in ("mf3dd", "mf3dn5"):
        out = []
        if g.get("bowl"):
            return out
        wt = bool(g.get("watertight"))
        tag = {"mf3d": "MF3D", "mf3dd": "MF3D drift", "mf3dn5": "MF3D 5mm-corr"}[kind]
        if wt and key in held:
            out.append(f"{tag} held-out 63")
        if kind == "mf3d" and wt:
            out.append("MF3D watertight 125")
        if wt:
            pass
        if not wt:
            out.append(f"{tag} non-watertight")
        return out
    if g.get("truth_src") == "ref":
        return []
    lab = "NV-3D clean" if kind == "nvc" else "NV-3D drifted"
    out = [f"{lab} {'99'}"]
    if kind == "nvd":
        out.append("NV-3D drifted TEST half" if zlib.crc32(key.encode()) % 2 == 1 else "NV-3D drifted dev half")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("csvdir", type=Path)
    ap.add_argument("--analytic", type=Path, nargs="*", default=[])
    ap.add_argument("--synth", type=Path, default=None)
    ap.add_argument("--held", type=Path, default=None)
    ap.add_argument("--scans", default="", help="kind=path,... override of the scan roots")
    a = ap.parse_args()
    a.csvdir.mkdir(parents=True, exist_ok=True)
    for kv in filter(None, a.scans.split(",")):
        k, v = kv.split("=")
        SCANS[k] = Path(v)
    held = set((a.held or a.root.parent / "keys_mf3d_heldout.txt").read_text().strip().split(","))
    items_rows, stats_rows, worse_rows = [], [], []
    for kind, scans in SCANS.items():
        if not (a.root / kind).exists():
            continue
        gts = {d.name: json.loads((d / "gt.json").read_text()) for d in sorted((scans / "orbit").iterdir()) if (d / "gt.json").exists()}
        cfgs = sorted(c.name for c in (a.root / kind).iterdir() if (c / "A/orbit").is_dir())
        refs = sorted({c.split("_")[0] for c in cfgs if c[:2] in ("r0", "r1")})
        groups = [(r, {v: f"{r}_{v}" for v in VARS}) for r in refs]
        if kind == "mf3d":      # perturbation runs: S / ALL under mask perturbation vs the unperturbed D (r0_D) on the same items
            for p in sorted({c.split("_")[0] for c in cfgs if c.startswith("p")}):
                groups.append((p, {"D": "r0_D", "S": f"{p}_S", "ALL": f"{p}_ALL"}))
        for ref, cmap in groups:
            data = {}
            for v, c in cmap.items():
                for k, g in gts.items():
                    j = load(a.root / kind / c, k)
                    t = truth_of(kind, g)
                    if j is None or t is None or not t > 0:
                        continue
                    e, it = est_of(j)
                    if e is None:
                        continue
                    data[(v, k)] = (100 * (e / t - 1), j, it, t, e)
            for (v, k), (er, j, it, t, e) in data.items():
                sl = (it or {}).get("support_local") or {}
                rf = (((j["result"].get("support") or {}).get("pose_correct") or {}).get("refine") or {})
                items_rows.append({"set": kind, "ref": ref, "variant": v, "key": k, "truth_ml": t, "est_ml": e, "signed_pct": er, "ape_pct": abs(er),
                                   "sl_status": sl.get("status"), "sl_dz_mm": sl.get("dz_mm"), "sl_n_ring": sl.get("n_ring"), "sl_fit": sl.get("fit"),
                                   "refine_mode": rf.get("mode")})
            by_sub: dict[str, list[str]] = {}
            for k, g in gts.items():
                for s in subsets(kind, k, g, held):
                    by_sub.setdefault(s, []).append(k)
            for sub, ks in by_sub.items():
                if ref.startswith("p") and "held-out" not in sub:
                    continue
                keys = [k for k in ks if all((v, k) in data for v in cmap)]
                if not keys:
                    continue
                ref_e = np.array([data[("D", k)][0] for k in keys])
                for v in cmap:
                    e = np.array([data[(v, k)][0] for k in keys])
                    row = {"set": kind, "subset": sub, "ref": ref, "variant": v, **paired_stats(e, ref_e if v != "D" else None)}
                    rm = [((data[(v, k)][1]["result"].get("support") or {}).get("pose_correct") or {}).get("refine", {}).get("mode") for k in keys]
                    row["refine_accept"] = float(np.mean([m == "refine" for m in rm])) if ref == "r1" else ""
                    sls = [((data[(v, k)][2] or {}).get("support_local") or {}) for k in keys]
                    if v != "D" and any(sls):
                        row["sl_fallback"] = float(np.mean([str(s.get("status", "")).startswith("fallback") for s in sls if s]))
                        row["sl_dz_med_mm"] = float(np.median([s.get("dz_mm") or 0.0 for s in sls if s]))
                        row["sl_dz_p90_mm"] = float(np.percentile([s.get("dz_mm") or 0.0 for s in sls if s], 90))
                    stats_rows.append(row)
                    if v != "D":
                        for k, ee, er in zip(keys, e, ref_e):
                            if abs(ee) - abs(er) > 2:
                                sl = (data[(v, k)][2] or {}).get("support_local") or {}
                                worse_rows.append({"set": kind, "subset": sub, "ref": ref, "variant": v, "key": k, "D_signed": er, f"{v}_signed": ee,
                                                   "d_ape": abs(ee) - abs(er), "sl_status": sl.get("status"), "sl_dz_mm": sl.get("dz_mm"),
                                                   "sl_n_ring": sl.get("n_ring"), "truth_ml": data[(v, k)][3]})
    aux = []
    for d in a.analytic:
        rows = [json.loads(f.read_text()) for f in sorted((d / "res").glob("*.json"))]
        ok = [r for r in rows if all(v in r and "error" not in r[v] and r[v].get("vol") for v in VARS)]
        t = np.array([r["truth_ml"] for r in ok])
        er = {v: 100 * (np.array([r[v]["vol"] for r in ok]) / t - 1) for v in VARS}
        for v in VARS:
            row = {"set": f"analytic {d.name}", "subset": "S18", "ref": "r0", "variant": v, **paired_stats(er[v], er["D"] if v != "D" else None)}
            sl = [r[v].get("support_local") or {} for r in ok]
            if v != "D":
                row["sl_fallback"] = float(np.mean([str(s.get("status", "")).startswith("fallback") for s in sl]))
                row["sl_dz_med_mm"] = float(np.median([s.get("dz_mm") or 0.0 for s in sl]))
                row["sl_dz_p90_mm"] = float(np.percentile([s.get("dz_mm") or 0.0 for s in sl], 90))
            aux.append(row)
        for r, ee in zip(ok, zip(*(er[v] for v in VARS))):
            items_rows.append({"set": f"analytic {d.name}", "ref": "r0", "key": r["key"], "truth_ml": r["truth_ml"],
                               **{f"signed_{v}": x for v, x in zip(VARS, ee)}, "sl_status": (r["S"].get("support_local") or {}).get("status"),
                               "sl_dz_mm": (r["S"].get("support_local") or {}).get("dz_mm")})
    if a.synth:
        rs = [json.loads(f.read_text()) for f in sorted((a.synth / "res").glob("*.json"))]
        for ref in ("r0", "r1"):
            for sub, filt in (("all items", lambda r: True), ("multi-item scenes (>=2 GT items)", lambda r: r["r0_D"]["n_gt_items"] >= 2),
                              ("single-item scenes", lambda r: r["r0_D"]["n_gt_items"] == 1)):
                cfg = lambda v: f"{ref}_{v}"   # noqa: E731
                tab = {}
                for r in rs:
                    if not all(cfg(v) in r and "error" not in r[cfg(v)] for v in VARS) or "r0_D" not in r or "error" in r["r0_D"] or not filt(r):
                        continue
                    per = {v: {i["id"]: i for i in r[cfg(v)]["items"]} for v in VARS}
                    for iid in set.intersection(*(set(p) for p in per.values())):
                        i0 = per["D"][iid]
                        if not i0.get("gt_ml") or i0["gt_ml"] <= 1 or i0["off_container"] or any(not per[v][iid].get("vol") for v in VARS):
                            continue
                        tab[(r["scene"], iid)] = {v: 100 * (per[v][iid]["vol"] / i0["gt_ml"] - 1) for v in VARS} | \
                            {"sl": per["S"][iid].get("support_local") or {}, "ng": r["r0_D"]["n_gt_items"]}
                if not tab:
                    continue
                ks = sorted(tab)
                er = {v: np.array([tab[k][v] for k in ks]) for v in VARS}
                for v in VARS:
                    row = {"set": "synth v4", "subset": sub, "ref": ref, "variant": v, **paired_stats(er[v], er["D"] if v != "D" else None)}
                    if v != "D":
                        sl = [tab[k]["sl"] for k in ks]
                        row["sl_fallback"] = float(np.mean([str(s.get("status", "")).startswith("fallback") for s in sl if s])) if any(sl) else ""
                        row["sl_dz_med_mm"] = float(np.median([s.get("dz_mm") or 0.0 for s in sl if s])) if any(sl) else ""
                    aux.append(row)
                if sub == "all items":
                    for k in ks:
                        items_rows.append({"set": "synth v4", "ref": ref, "key": f"{k[0]}:{k[1]}", "n_gt_items": tab[k]["ng"],
                                           **{f"signed_{v}": tab[k][v] for v in VARS}, "sl_status": tab[k]["sl"].get("status"), "sl_dz_mm": tab[k]["sl"].get("dz_mm")})
                    if ref == "r1":
                        pass
    def write(name, rows):
        if not rows:
            return
        cols = list(dict.fromkeys(c for r in rows for c in r))
        with open(a.csvdir / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        print(a.csvdir / name, len(rows))
    write("stats.csv", stats_rows)
    write("items.csv", items_rows)
    write("worse.csv", worse_rows)
    write("aux.csv", aux)


if __name__ == "__main__":
    main()
