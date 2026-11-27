"""Verifier-2 analysis, own implementation (NOT final_stats.py): metrics + paired bootstrap from the long CSV written by verify2_collect.py.

    python -m eval.verify2_analyze ALL.csv HELD.txt [--synth-dir DIR --items items_synth.csv]
APE = |est/truth - 1| x 100; median APE, median / mean signed, mean APE, p90, share < 5 %; CI = paired bootstrap over scans (10 000 draws, seed 12345,
percentile 2.5 / 97.5) of the DIFFERENCE of the median APEs (a - b); a scan is paired only if both configs have status ok.
"""
from __future__ import annotations

import argparse
import csv
import json
import zlib
from pathlib import Path

import numpy as np

NB, SEED = 10000, 12345


def fnum(x):
    try:
        return float(x) if x not in ("", None, "None") else None
    except ValueError:
        return None


def stats(s: np.ndarray) -> dict:
    a = np.abs(s)
    return {"n": len(s), "med": float(np.median(a)), "mean": float(a.mean()), "med_signed": float(np.median(s)), "mean_signed": float(s.mean()),
            "p90": float(np.percentile(a, 90)), "u5": float((a < 5).mean() * 100)}


def boot(a: np.ndarray, b: np.ndarray) -> tuple[float, float, float]:
    rng = np.random.default_rng(SEED)
    ix = rng.integers(0, len(a), (NB, len(a)))
    d = np.median(np.abs(a)[ix], 1) - np.median(np.abs(b)[ix], 1)
    lo, hi = np.percentile(d, [2.5, 97.5])
    return float(np.median(np.abs(a)) - np.median(np.abs(b))), float(lo), float(hi)


def load(path: Path) -> dict:
    """{(set, cfg): {key: row}}"""
    out: dict = {}
    for r in csv.DictReader(open(path)):
        out.setdefault((r["set"], r["cfg"]), {})[r["key"]] = r
    return out


def signed(rows: dict, keys) -> dict:
    """{key: signed % error} for status-ok rows among keys."""
    o = {}
    for k in keys:
        r = rows.get(k)
        if r and r["status"] == "ok" and fnum(r["truth"]) and fnum(r["est"]) is not None:
            o[k] = 100 * (fnum(r["est"]) / fnum(r["truth"]) - 1)
    return o


def subsets(data: dict, setn: str, held: set) -> dict[str, list[str]]:
    """subset name -> keys, from the rows of any config of this set (truth / watertight flags are config independent)."""
    rows = next((v for (s, c), v in data.items() if s == setn), {})
    mf = setn.startswith("mf")
    out: dict[str, list[str]] = {}
    for k, r in rows.items():
        if mf:
            if r["bowl"] == "True":
                continue
            wt = r["watertight"] == "True"
            if wt and k in held:
                out.setdefault("held-out 63", []).append(k)
            if wt and setn == "mf3d":
                out.setdefault("watertight 125", []).append(k)
            if not wt and setn == "mf3d":
                out.setdefault("non-watertight", []).append(k)
        else:
            if r["truth_src"] == "ref":
                continue
            out.setdefault("all 99", []).append(k)
            if setn in ("nvd", "nv_s1", "nv_s1x15", "nv_n5_dd"):
                out.setdefault("test half" if zlib.crc32(k.encode()) % 2 == 1 else "dev half", []).append(k)
    return out


def table(data: dict, held: set, cfgs=("F", "P", "L"), sets=None, base_for_delta=("P", "L")) -> str:
    L = [f"| set | subset | cfg | n | med APE | med signed | mean signed | mean APE | p90 | <5 % | d vs {base_for_delta[0]} [95 % CI] | d vs {base_for_delta[1]} [95 % CI] |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for setn in sets or sorted({s for s, _ in data}):
        for sub, keys in subsets(data, setn, held).items():
            have = [c for c in cfgs if (setn, c) in data]
            S = {c: signed(data[(setn, c)], keys) for c in have}
            common = [k for k in keys if all(k in S[c] for c in have)]
            if len(common) < 3:
                continue
            for c in have:
                e = np.array([S[c][k] for k in common])
                st = stats(e)
                cell = {}
                for b in base_for_delta:
                    if b in S and b != c:
                        d, lo, hi = boot(e, np.array([S[b][k] for k in common]))
                        cell[b] = f"{d:+.2f} [{lo:+.2f}, {hi:+.2f}]"
                L.append(f"| {setn} | {sub} | {c} | {st['n']} | {st['med']:.2f} | {st['med_signed']:+.2f} | {st['mean_signed']:+.2f} | {st['mean']:.2f} | {st['p90']:.1f} | {st['u5']:.0f} | {cell.get(base_for_delta[0], '')} | {cell.get(base_for_delta[1], '')} |")
    return "\n".join(L)


def agreement(data: dict) -> str:
    """per-scan agreement of est with each ref_* column: identical / differing / max |rel diff|, median |rel diff| of the differing ones."""
    L = ["| set | cfg | ref | n compared | bit-identical | differ | max rel diff (%) | median rel diff of differing (%) | scans with ref missing |", "|---|---|---|---|---|---|---|---|---|"]
    for (s, c), rows in sorted(data.items()):
        refs = [k for k in next(iter(rows.values())) if k.startswith("ref_")]
        for rf in refs:
            n = same = miss = 0
            rel = []
            for r in rows.values():
                if r["status"] not in ("ok", "excluded") or fnum(r["est"]) is None:
                    continue
                x = fnum(r[rf])
                if x is None:
                    miss += 1
                    continue
                n += 1
                e = fnum(r["est"])
                if e == x:
                    same += 1
                else:
                    rel.append(100 * abs(e / x - 1))
            if n:
                L.append(f"| {s} | {c} | {rf[4:]} | {n} | {same} | {n - same} | {max(rel) if rel else 0:.3g} | {np.median(rel) if rel else 0:.3g} | {miss} |")
    return "\n".join(L)


def ref_medians(data: dict, held: set) -> str:
    """median APE of each ref_* column (older / recorded runs) next to mine on the same scans: why do L numbers differ from VERIFY.md / BEST_RESULTS.md?"""
    L = ["| set | subset | cfg | ref | n | median APE ref | median APE mine |", "|---|---|---|---|---|---|---|"]
    for (st, c), rows in sorted(data.items()):
        refs = [k for k in next(iter(rows.values())) if k.startswith("ref_")]
        for rf in refs:
            for sub, keys in subsets(data, st, held).items():
                ok = [k for k in keys if k in rows and rows[k]["status"] == "ok" and fnum(rows[k][rf]) is not None]
                if len(ok) < 10:
                    continue
                m = [abs(100 * (fnum(rows[k]["est"]) / fnum(rows[k]["truth"]) - 1)) for k in ok]
                r = [abs(100 * (fnum(rows[k][rf]) / fnum(rows[k]["truth"]) - 1)) for k in ok]
                L.append(f"| {st} | {sub} | {c} | {rf[4:]} | {len(ok)} | {np.median(r):.2f} | {np.median(m):.2f} |")
    return "\n".join(L)


def run_to_run(data: dict, a=("nvd", "F"), b=("nvd", "F2")) -> str:
    out = []
    for setn in sorted({s for s, c in data if c == "F2"}):
        A, B = data[(setn, "F")], data[(setn, "F2")]
        ks = [k for k in A if k in B and A[k]["status"] == "ok" and B[k]["status"] == "ok"]
        diff = [100 * abs(fnum(A[k]["est"]) / fnum(B[k]["est"]) - 1) for k in ks if fnum(A[k]["est"]) != fnum(B[k]["est"])]
        out.append(f"- {setn}: F vs F2 over {len(ks)} scans, differing {len(diff)}, max rel diff {max(diff) if diff else 0:.3g} %")
    return "\n".join(out)


def inclusion(data: dict) -> str:
    L = ["| set | cfg | rows | ok | error | noitem | excluded (truth n/a) |", "|---|---|---|---|---|---|---|"]
    for (s, c), rows in sorted(data.items()):
        cnt = {k: sum(r["status"] == k for r in rows.values()) for k in ("ok", "error", "noitem", "excluded")}
        L.append(f"| {s} | {c} | {len(rows)} | {cnt['ok']} | {cnt['error']} | {cnt['noitem']} | {cnt['excluded']} |")
    return "\n".join(L)


def fallbacks(data: dict, held: set) -> str:
    L = ["| set | subset | cfg | n | refine accepted % | support-local fallback % (largest item) | support-local applied (dz>0) % | dish ok % | fuse stride 1 % | median s/scan |", "|---|---|---|---|---|---|---|---|---|---|"]
    for (s, c), rows in sorted(data.items()):
        if c not in ("F", "F2"):
            continue
        for sub, keys in subsets(data, s, held).items():
            rr = [rows[k] for k in keys if k in rows and rows[k]["status"] == "ok"]
            if not rr:
                continue
            pct = lambda f: 100 * np.mean([f(r) for r in rr])                                 # noqa: E731
            sec = [fnum(r["seconds"]) for r in rr if fnum(r["seconds"])]
            L.append(f"| {s} | {sub} | {c} | {len(rr)} | {pct(lambda r: r['refine_mode'] == 'refine'):.0f} | {pct(lambda r: r['sl_status'].startswith('fallback')):.0f} | "
                     f"{pct(lambda r: (fnum(r['sl_dz']) or 0) > 0):.0f} | {pct(lambda r: r['dish'] == 'ok'):.0f} | {pct(lambda r: r['stride'] == '1'):.0f} | {np.median(sec) if sec else 0:.0f} |")
    return "\n".join(L)


def seconds(data: dict) -> str:
    L = ["| set | " + " | ".join(["F", "P", "L", "Fr", "Fv", "Fs", "Pv", "Ps"]) + " |", "|---|" + "---|" * 8]
    for s in sorted({s for s, _ in data}):
        cells = []
        for c in ["F", "P", "L", "Fr", "Fv", "Fs", "Pv", "Ps"]:
            v = [fnum(r["seconds"]) for r in data.get((s, c), {}).values() if r["status"] in ("ok", "excluded") and fnum(r["seconds"])]
            cells.append(f"{np.median(v):.0f}" if v else "")
        L.append(f"| {s} | " + " | ".join(cells) + " |")
    return "\n".join(L)


def fallback_equals_ref(data: dict, setn: str, ref_cfg: str) -> str:
    """scans where F neither refined, nor applied support-local, nor used the dish surface: is est(F) == est(ref_cfg)?"""
    F, R = data[(setn, "F")], data[(setn, ref_cfg)]
    ks = [k for k, r in F.items() if r["status"] == "ok" and r["refine_mode"] != "refine" and not ((fnum(r["sl_dz"]) or 0) > 0) and r["dish"] != "ok" and k in R and R[k]["status"] == "ok"]
    same = sum(fnum(F[k]["est"]) == fnum(R[k]["est"]) for k in ks)
    mx = max([100 * abs(fnum(F[k]["est"]) / fnum(R[k]["est"]) - 1) for k in ks] + [0])
    return f"{setn}: {len(ks)} pure-fallback scans, F == {ref_cfg} exactly on {same}, max rel diff {mx:.3g} %"


def synth(root: Path, items_csv: Path) -> str:
    I = {(r["scene"], int(r["id"])): r for r in csv.DictReader(open(items_csv))}
    out = []
    for ds in ("v3", "v4"):
        d = root / f"synth_{ds}"
        if not d.is_dir():
            continue
        gt = {k: float(r["gt"]) for k, r in I.items() if r["ds"] == ds}
        scenes = sorted({k[0] for k in gt})
        est: dict = {}
        tot: dict = {}
        nerr = {}
        for rg in ("R0", "R2"):
            e, t = {}, {}
            nerr[rg] = 0
            for f in sorted((d / rg).glob("*.json")):
                j = json.loads(f.read_text())
                if "error" in j:
                    nerr[rg] += 1
                    continue
                t[j["scene"]] = 0.0
                for it in j["items"]:
                    g = it.get("gt_id", it["id"])
                    if it.get("volume_ml") is not None and (it.get("volume_envelope_ml") or 0) > 0:
                        t[j["scene"]] += float(it["volume_ml"])
                    if g and g > 0 and it.get("volume_ml") is not None:
                        e[(j["scene"], int(g))] = e.get((j["scene"], int(g)), 0.0) + float(it["volume_ml"])
            est[rg], tot[rg] = e, t
        out.append(f"#### synth {ds}: GT items {len(gt)} in {len(scenes)} scenes; scenes with errors R0/R2: {nerr['R0']}/{nerr['R2']}")
        out.append("| rung | matched items | median APE matched | median signed matched | <5 % matched | median APE, unmatched = 100 % | share APE<5 % (all GT items) | scene total-volume median abs err % | mean signed scene total % | scenes |")
        out.append("|---|---|---|---|---|---|---|---|---|---|")
        both = [k for k in gt if k in est["R0"] and k in est["R2"]]
        for rg in ("R0", "R2"):
            m = [k for k in gt if k in est[rg]]
            e = np.array([100 * (est[rg][k] / gt[k] - 1) for k in m])
            full = np.array([abs(e_) for e_ in e] + [100.0] * (len(gt) - len(m)))
            sc = [s for s in scenes if s in tot[rg]]
            ts = np.array([100 * (tot[rg][s] / sum(v for k, v in gt.items() if k[0] == s) - 1) for s in sc])
            out.append(f"| {rg} | {len(m)} of {len(gt)} | {np.median(np.abs(e)):.1f} | {np.median(e):+.1f} | {(np.abs(e) < 5).mean() * 100:.0f} | {np.median(full):.1f} | {(full < 5).mean() * 100:.1f} | {np.median(np.abs(ts)):.1f} | {ts.mean():+.1f} | {len(sc)} |")
        e0 = np.array([100 * (est["R0"][k] / gt[k] - 1) for k in both])
        e2 = np.array([100 * (est["R2"][k] / gt[k] - 1) for k in both])
        sc = np.array([k[0] for k in both])
        us = sorted(set(sc))
        rng = np.random.default_rng(SEED)
        ix = {s: np.nonzero(sc == s)[0] for s in us}
        dd = []
        for _ in range(NB):
            pick = rng.integers(0, len(us), len(us))
            sel = np.concatenate([ix[us[p]] for p in pick])
            dd.append(np.median(np.abs(e2[sel])) - np.median(np.abs(e0[sel])))
        lo, hi = np.percentile(dd, [2.5, 97.5])
        out.append(f"\nmatched in both rungs: {len(both)}; median APE R2 {np.median(np.abs(e2)):.1f} vs R0 {np.median(np.abs(e0)):.1f}, change {np.median(np.abs(e2)) - np.median(np.abs(e0)):+.1f} [{lo:+.1f}, {hi:+.1f}] (scene-clustered bootstrap)\n")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", type=Path)
    ap.add_argument("held", type=Path)
    ap.add_argument("--synth-dir", type=Path)
    ap.add_argument("--items", type=Path)
    a = ap.parse_args()
    held = set(a.held.read_text().strip().split(","))
    data = load(a.csv)
    print("## main table\n" + table(data, held))
    print("\n## ablation (clean sets): P, +one component, F, F minus one component\n" + table(data, held, cfgs=("P", "Pv", "Ps", "Fr", "Fv", "Fs", "F"), sets=["mf3d", "nvc"], base_for_delta=("P", "F")) + "\n\n(dish surface off, one at a time, held-out 63 / NV 99)\n" + table(data, held, cfgs=("P", "Fd", "F"), sets=["mf3d", "nvc"], base_for_delta=("P", "F")))
    print("\n## per-scan agreement with recorded / older runs\n" + agreement(data))
    print("\n## older runs, median APE on the same scans\n" + ref_medians(data, held))
    print("\n## run-to-run (F vs F2)\n" + run_to_run(data))
    print("\n## median seconds per scan (cluster, 2 cores, shared nodes)\n" + seconds(data))
    for ref in ("Pv", "Fr"):
        for st in ("mf3d", "nvc"):
            if (st, "F") in data and (st, ref) in data:
                print("\nfallback-equals-" + ref + ": " + fallback_equals_ref(data, st, ref))
    print("\n## inclusion\n" + inclusion(data))
    print("\n## fallbacks\n" + fallbacks(data, held))
    if a.synth_dir:
        print("\n## synth\n" + synth(a.synth_dir, a.items))


if __name__ == "__main__":
    main()
