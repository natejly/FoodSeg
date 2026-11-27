"""Final no-flag default evaluation: per-set / per-config tables + paired bootstrap (numpy, runs anywhere; reuses real_defaults_stats / synthstack_report).

    python -m eval.final_stats OUTROOT CSVDIR [--held keys_mf3d_heldout.txt] [--scans kind=path,...] [--items results/error_budget/synth/items.csv]
OUTROOT = $PROJ/resume_final/out written by scripts/bouchet/final_submit.sh:
  OUTROOT/<set>/<cfg>/A/orbit/<key>.json          set mf3d|nvc|nvd|mf3dd|mf3dn5, cfg F|P|A|L   (eval.mf3d_e2e_run; truth/subsets = real_defaults_stats)
  OUTROOT/analytic_<2|5c>/res/<shape>_s*.json     {F,P,L: {vol,...}, truth_ml}                  (eval.final_analytic)
  OUTROOT/synth_<v3|v4>/<rung>/<scene>.json       rung R0|R1|R1b|R2|R3|R2sam                    (eval.final_synth_run; truth/subsets = results/error_budget/synth/items.csv)
Writes CSVDIR/stats.csv + stats.md (one row per set x subset x config) and items.csv.  Columns: n, median / mean APE, median / mean signed %, p90, share APE < 5 (10, 20 synth
only) %, d_<ref>_med_ape (+ 95 % CI, paired bootstrap 10000, seed 0, items for MF3D / NV-3D / analytic, scenes for synth) for ref in P, L, A (synth: previous rung, R0),
refine_accept (result.support.pose_correct.refine.mode == "refine"), s_fallback (largest item's support_local.status starts with "fallback"), dish_rate
(result.support.dish_surface.status == "ok"), seconds (median per scan/scene).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from eval import real_defaults_stats as RS
from eval import synthstack_report as SR

REPO = Path(__file__).resolve().parents[2]
CFGS = ["F", "P", "A", "L"]
REFS = ["P", "L", "A"]
RUNGS = ["R0", "R1", "R1b", "R2", "R3"]


def base(e: np.ndarray) -> dict:
    a = np.abs(e)
    return {"n": len(e), "med_ape": float(np.median(a)), "mean_ape": float(a.mean()), "med_signed": float(np.median(e)), "mean_signed": float(e.mean()),
            "p90": float(np.percentile(a, 90)), "frac_u5": float((a < 5).mean()), "frac_u10": float((a < 10).mean()), "frac_u20": float((a < 20).mean())}


def delta(e: np.ndarray, ref: np.ndarray, tag: str, clusters=None) -> dict:
    """median-APE difference e - ref with paired bootstrap CI; over items, or over `clusters` (scene ids) when given."""
    if clusters is None:
        r = RS.paired_stats(e, ref)
        d, lo, hi = r["d_med_ape"], r["d_med_lo"], r["d_med_hi"]
    else:
        d, (lo, hi) = SR.boot(np.asarray(clusters), np.abs(e), np.abs(ref))
    return {f"d_{tag}": d, f"d_{tag}_lo": float(lo), f"d_{tag}_hi": float(hi), f"worse2_{tag}": int((np.abs(e) - np.abs(ref) > 2).sum()),
            f"better2_{tag}": int((np.abs(e) - np.abs(ref) < -2).sum())}


def rate(xs: list) -> float | str:
    xs = [x for x in xs if x is not None]
    return float(np.mean(xs)) if xs else ""


def info_of(res: dict, item: dict | None) -> dict:
    """refine acceptance / S fallback / dish use / from one run_meal result (+ its largest item)."""
    sup = (res or {}).get("support") or {}
    rf = (sup.get("pose_correct") or {}).get("refine") or {}
    sl = (item or {}).get("support_local") or {}
    ds = sup.get("dish_surface")
    return {"refine": (rf.get("mode") == "refine") if rf else None,
            "sfb": str(sl.get("status", "")).startswith("fallback") if sl.get("status") is not None else None,
            "dish": (ds.get("status") == "ok") if ds else None}


def agg(rows: list[dict], secs: list) -> dict:
    return {"refine_accept": rate([r["refine"] for r in rows]), "s_fallback": rate([r["sfb"] for r in rows]), "dish_rate": rate([r["dish"] for r in rows]),
            "seconds": float(np.median([s for s in secs if s is not None])) if any(s is not None for s in secs) else ""}


def mf3d_like(root: Path, scans: dict, held: set, out: list, items_out: list) -> None:
    for kind, sc in scans.items():
        if not (root / kind).exists():
            continue
        gts = {d.name: json.loads((d / "gt.json").read_text()) for d in sorted((sc / "orbit").iterdir()) if (d / "gt.json").exists()}
        cfgs = [c for c in CFGS if (root / kind / c / "A/orbit").is_dir()]
        data = {}
        for c in cfgs:
            for k, g in gts.items():
                j, t = RS.load(root / kind / c, k), RS.truth_of(kind, g)
                if j is None or t is None or not t > 0:
                    continue
                e, it = RS.est_of(j)
                if e is not None:
                    data[(c, k)] = (100 * (e / t - 1), info_of(j["result"], it), j.get("seconds"))
        by_sub: dict[str, list[str]] = {}
        for k, g in gts.items():
            for s in RS.subsets(kind, k, g, held):
                by_sub.setdefault(s, []).append(k)
        for (c, k), (er, inf, _) in data.items():
            items_out.append({"set": kind, "cfg": c, "key": k, "signed_pct": er, "ape_pct": abs(er), **{f"i_{a}": b for a, b in inf.items()}})
        for sub, ks in by_sub.items():
            keys = [k for k in ks if all((c, k) in data for c in cfgs)]
            if not keys:
                continue
            E = {c: np.array([data[(c, k)][0] for k in keys]) for c in cfgs}
            for c in cfgs:
                row = {"set": kind, "subset": sub, "cfg": c, **base(E[c])}
                for r in REFS:
                    if c != r and r in E:
                        row.update(delta(E[c], E[r], r))
                row.update(agg([data[(c, k)][1] for k in keys], [data[(c, k)][2] for k in keys]))
                out.append(row)


def analytic(root: Path, out: list, items_out: list) -> None:
    for d in sorted(root.glob("analytic_*")):
        rows = [json.loads(f.read_text()) for f in sorted((d / "res").glob("*.json"))]
        cfgs = [c for c in ("F", "P", "L") if rows and all(c in r for r in rows)]
        ok = [r for r in rows if all(c in r and "error" not in r[c] and r[c].get("vol") for c in cfgs)]
        if not ok:
            continue
        t = np.array([r["truth_ml"] for r in ok])
        E = {c: 100 * (np.array([r[c]["vol"] for r in ok]) / t - 1) for c in cfgs}
        for c in cfgs:
            row = {"set": d.name, "subset": "S18", "cfg": c, **base(E[c])}
            for r in ("P", "L"):
                if c != r and r in E:
                    row.update(delta(E[c], E[r], r))
            row["s_fallback"] = rate([str((x[c].get("support_local") or {}).get("status", "")).startswith("fallback") if x[c].get("support_local") else None for x in ok])
            out.append(row)
        for i, r in enumerate(ok):
            items_out.append({"set": d.name, "key": r["key"], "truth_ml": r["truth_ml"], **{f"signed_{c}": E[c][i] for c in cfgs}})


def synth(root: Path, items_csv: Path, out: list, items_out: list) -> None:
    I = {(r["scene"], int(r["id"])): r for r in csv.DictReader(open(items_csv))}
    for d in sorted(root.glob("synth_*")):
        ds = d.name.split("_", 1)[1]
        est, meta = {}, {}
        for rg in RUNGS + ["R2sam"]:
            if not (d / rg).is_dir():
                continue
            e = {}
            for f in sorted((d / rg).glob("*.json")):
                j = json.loads(f.read_text())
                if "error" in j:
                    continue
                big = max([it for it in j["items"] if (it.get("volume_envelope_ml") or 0) > 0], key=lambda it: it["volume_envelope_ml"], default=None)
                meta[(rg, j["scene"])] = (info_of({"support": {"pose_correct": {"refine": j.get("refine")}, "dish_surface": j.get("dish_surface")}}, big), j.get("seconds"))
                for it in j["items"]:      # several pipeline items on one GT item are summed (a split item), as synthstack_gap_report
                    g = it.get("gt_id", it["id"])
                    if g and g > 0 and it.get("volume_ml") is not None:
                        e[(j["scene"], int(g))] = e.get((j["scene"], int(g)), 0.0) + float(it["volume_ml"])
            est[rg] = e
        have = [r for r in RUNGS if r in est]
        if not have:
            continue
        keys_all = [k for k, r in I.items() if r["ds"] == ds]
        gt_all = {k: float(I[k]["gt"]) for k in keys_all}
        terc = np.percentile(list(gt_all.values()), [100 / 3, 200 / 3]) if gt_all else (0, 0)
        subs = {"all": lambda r, g: True, "isolated": lambda r, g: r["stacked"] != "True", "stacked": lambda r, g: r["stacked"] == "True",
                "rigid": lambda r, g: r["source"] == "nv3d", "soft/pile": lambda r, g: r["source"] == "procedural_piece",
                "leaf": lambda r, g: r["source"] == "procedural_leaves", "topping/sauce": lambda r, g: r["source"] == "procedural_topping",
                "bowl": lambda r, g: r["container"] == "bowl", "plate": lambda r, g: r["container"] != "bowl",
                "size small": lambda r, g: g <= terc[0], "size mid": lambda r, g: terc[0] < g <= terc[1], "size large": lambda r, g: g > terc[1]}
        blocks = [(have, have)]
        if "R2sam" in est:
            blocks.append((["R2", "R2sam"], ["R2", "R2sam"]))
        for names, _ in blocks:
            keys = [k for k in keys_all if all(k in est[n] for n in names)]
            for sn, f in subs.items():
                ks = [k for k in keys if f(I[k], gt_all[k])]
                if len(ks) < 3:
                    continue
                g = np.array([gt_all[k] for k in ks])
                sc = np.array([k[0] for k in ks])
                E = {n: 100 * (np.array([est[n][k] for k in ks]) / g - 1) for n in names}
                for i, n in enumerate(names):
                    row = {"set": f"synth {ds}" + (" (R2 vs SAM masks)" if names == ["R2", "R2sam"] else ""), "subset": sn, "cfg": n, **base(E[n])}
                    if i:
                        row.update(delta(E[n], E[names[i - 1]], "prev", sc))
                    if n != names[0]:
                        row.update(delta(E[n], E[names[0]], names[0], sc))
                    scs = sorted(set(sc))
                    m = [meta[(n, s)] for s in scs if (n, s) in meta]
                    row.update(agg([x[0] for x in m], [x[1] for x in m]))
                    out.append(row)
                if sn == "all" and names == have:
                    for i, k in enumerate(ks):
                        items_out.append({"set": f"synth {ds}", "key": f"{k[0]}:{k[1]}", "gt_ml": g[i], **{f"signed_{n}": E[n][i] for n in names}})


def write(path: Path, rows: list[dict]) -> None:
    if rows:
        cols = list(dict.fromkeys(c for r in rows for c in r))
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, restval="")
            w.writeheader()
            w.writerows(rows)
        print(path, len(rows))


def markdown(rows: list[dict]) -> str:
    L, cur = [], None
    f = lambda r, k, p=1, s=1: "" if r.get(k) in (None, "") else f"{s * r[k]:.{p}f}"          # noqa: E731
    for r in rows:
        if (r["set"], r["subset"]) != cur:
            cur = (r["set"], r["subset"])
            L += ["", f"### {r['set']} / {r['subset']}", "", "| cfg | n | median APE | median signed | mean signed | mean APE | p90 | <5 % | <10 % | <20 % | d vs P [CI] | d vs L [CI] | d vs A [CI] | d vs R0 [CI] | d vs R2 [CI] | d vs prev [CI] | refine acc | S fallback | dish | s |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        d = lambda t: "" if f"d_{t}" not in r else f"{r[f'd_{t}']:+.1f} [{r[f'd_{t}_lo']:+.1f}, {r[f'd_{t}_hi']:+.1f}]"          # noqa: E731
        L.append(f"| {r['cfg']} | {r['n']} | {f(r, 'med_ape')} | {f(r, 'med_signed')} | {f(r, 'mean_signed')} | {f(r, 'mean_ape')} | {f(r, 'p90')} | {f(r, 'frac_u5', 0, 100)} | "
                 f"{f(r, 'frac_u10', 0, 100)} | {f(r, 'frac_u20', 0, 100)} | {d('P')} | {d('L')} | {d('A')} | {d('R0')} | {d('R2')} | {d('prev')} | {f(r, 'refine_accept', 2)} | {f(r, 's_fallback', 2)} | {f(r, 'dish_rate', 2)} | {f(r, 'seconds', 0)} |")
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("csvdir", type=Path)
    ap.add_argument("--held", type=Path, default=None)
    ap.add_argument("--scans", default="", help="kind=path,... override of the scan roots (real_defaults_stats.SCANS)")
    ap.add_argument("--items", type=Path, default=REPO / "results/error_budget/synth/items.csv")
    a = ap.parse_args(argv)
    a.csvdir.mkdir(parents=True, exist_ok=True)
    scans = dict(RS.SCANS)
    for kv in filter(None, a.scans.split(",")):
        k, v = kv.split("=")
        scans[k] = Path(v)
    held = set((a.held or a.root.parent / "keys_mf3d_heldout.txt").read_text().strip().split(","))
    out, items_out = [], []
    mf3d_like(a.root, scans, held, out, items_out)
    analytic(a.root, out, items_out)
    synth(a.root, a.items, out, items_out)
    write(a.csvdir / "stats.csv", out)
    write(a.csvdir / "items.csv", items_out)
    (a.csvdir / "stats.md").write_text(markdown(out))


if __name__ == "__main__":
    main()
