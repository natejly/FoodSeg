"""Tables for the pose-correction benchmark (numpy only).

    python -m eval.posecorr_report mf3d BASE_RAW CORR_RAW GT_ROOT        (raw/A/orbit/*.json of two mf3d_e2e_run --volume auto runs)
    python -m eval.posecorr_report synth ROWS.json [ROWS.json ...] AMODAL_ROWS_DIR   (eval.posecorr_synth rows; stk from amodal rows_{val,test}.json)

MF3D: watertight non-bowl scans, volume vs the exact mesh volume, categories sorted alphabetically, even = dev, odd = held-out (as eval.mf3d_geom_select).
Synth: val+test, gt_ml > 1, on the dish, stack fraction < 0.10, not leaf. Paired bootstrap (10k) over scans / items of the change in |APE| (D -> PC).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np


def stat(ape, bias):
    return f"{np.median(ape):.1f} / {np.mean(ape):.1f} / {np.median(bias):+.1f}"


def boot(a, b, n=10000, seed=0):
    """Paired bootstrap of (b - a) in median and mean |APE| (pp): [point, 2.5 %, 97.5 %] each."""
    rng = np.random.default_rng(seed); a, b = np.asarray(a), np.asarray(b); k = len(a)
    ix = rng.integers(0, k, (n, k))
    out = []
    for f in (np.median, np.mean):
        d = f(b[ix], axis=1) - f(a[ix], axis=1)
        out.append(f"{f(b) - f(a):+.2f} [{np.percentile(d, 2.5):+.2f}, {np.percentile(d, 97.5):+.2f}]")
    return out


def report(rows, label):
    """rows: [(key, ape_base, bias_base, ape_corr, bias_corr)]"""
    a = np.array([r[1] for r in rows]); ba = np.array([r[2] for r in rows]); b = np.array([r[3] for r in rows]); bb = np.array([r[4] for r in rows])
    med, mean = boot(a, b)
    d = b - a
    return (f"| {label} | {len(rows)} | {stat(a, ba)} | {stat(b, bb)} | {med} | {mean} | {int((d < -2).sum())} / {int((d > 2).sum())} |")


HEAD = ["| set | n | base APE med / mean / bias (%) | corrected APE med / mean / bias (%) | paired d median APE, pp [95 % CI] | paired d mean APE, pp [95 % CI] | better / worse by >2 pp |",
        "|---|---|---|---|---|---|---|"]


def mf3d(base, corr, gt_root):
    def load(raw):
        out = {}
        for f in sorted(Path(raw, "A/orbit").glob("*.json")):
            r = json.loads(f.read_text()); res = r.get("result")
            if not res or "error" in r:
                continue
            gt = json.loads(Path(gt_root, r["key"], "gt.json").read_text())
            if gt["bowl"] or not gt["watertight"]:
                continue
            items = [i for i in res["items"] if i["volume_envelope_ml"] > 0]
            if not items:
                continue
            v = sum(i.get("volume_ml") or 0.0 for i in items)
            out[r["key"]] = dict(cat=re.sub(r"\(bowl\)", "", gt["category"]).strip().lower(), bias=100 * (v - gt["mesh_vol"]) / gt["mesh_vol"],
                                 mode=res["support"].get("pose_correct", {}).get("mode", "off"), carve=res["support"].get("carve", {}).get("used"),
                                 sig=res["support"].get("carve", {}).get("sigma_mm"), secs=r.get("seconds"))
        return out
    B, C = load(base), load(corr)
    keys = sorted(set(B) & set(C)); cats = sorted({B[k]["cat"] for k in keys}); dev = {c for i, c in enumerate(cats) if i % 2 == 0}
    mk = lambda ks: [(k, abs(B[k]["bias"]), B[k]["bias"], abs(C[k]["bias"]), C[k]["bias"]) for k in ks]
    print("\n".join(HEAD))
    print(report(mk([k for k in keys if B[k]["cat"] not in dev]), "held-out categories"))
    print(report(mk([k for k in keys if B[k]["cat"] in dev]), "dev categories"))
    print(report(mk(keys), "all"))
    for name, ks in (("held-out", [k for k in keys if B[k]["cat"] not in dev]), ("all", keys)):
        modes = [C[k]["mode"] for k in ks]
        print(f"\n{name}: pose_correct modes {{{', '.join(f'{m}: {modes.count(m)}' for m in sorted(set(modes)))}}}; carve used base/corr {sum(bool(B[k]['carve']) for k in ks)}/{sum(bool(C[k]['carve']) for k in ks)}; "
              f"sigma_hat median base/corr {np.median([B[k]['sig'] or np.nan for k in ks]):.3f}/{np.median([C[k]['sig'] or np.nan for k in ks]):.3f} mm; "
              f"seconds per scan median base/corr {np.nanmedian([B[k]['secs'] or np.nan for k in ks]):.1f}/{np.nanmedian([C[k]['secs'] or np.nan for k in ks]):.1f}")
    fb = [k for k in keys if C[k]["mode"] in ("none", "plane_only")]
    if fb:
        print(f"\nplane-only fallback scans (all {len(fb)}): median |APE| base {np.median([abs(B[k]['bias']) for k in fb]):.1f} corr {np.median([abs(C[k]['bias']) for k in fb]):.1f}")


def synth(files, amodal):
    rows = [r for f in files for r in json.loads(Path(f).read_text())]
    stk = {}
    for sp in ("val", "test"):
        for r in json.loads(Path(amodal, f"rows_{sp}.json").read_text()):
            stk[(r["scene"], r["id"])] = r["stk"]
    by = {}
    for r in rows:
        if r["gt_ml"] <= 1 or r["off_container"] or r["kind"] == "leaf" or not (0 <= stk.get((r["scene"], r["item"]), 1) < 0.10):
            continue
        by.setdefault((r["scene"], r["item"]), {})[r["cond"]] = r
    both = {k: v for k, v in by.items() if "D" in v and "PC" in v}
    ape = lambda r: 100 * (r["vol_ml"] - r["gt_ml"]) / r["gt_ml"]
    mk = lambda f: [(k, abs(ape(v["D"])), ape(v["D"]), abs(ape(v["PC"])), ape(v["PC"])) for k, v in both.items() if f(v)]
    print("\n".join(HEAD))
    print(report(mk(lambda v: True), "val+test non-stacked non-leaf, auto (all items)"))
    print(report(mk(lambda v: v["D"]["carved"] and v["PC"]["carved"]), "  of which carved in both"))
    modes = [v["PC"]["pose_mode"] for v in both.values()]
    print(f"\nPC modes over items {{{', '.join(f'{m}: {modes.count(m)}' for m in sorted(set(modes)))}}}; carve gate pass D/PC {sum(v['D']['carved'] for v in both.values())}/{sum(v['PC']['carved'] for v in both.values())} of {len(both)}; "
          f"sigma_hat median D/PC {np.median([v['D']['sigma_mm'] or np.nan for v in both.values()]):.2f}/{np.median([v['PC']['sigma_mm'] or np.nan for v in both.values()]):.2f} mm; pose_correct seconds median {np.median([v['PC']['pose_s'] for v in both.values()]):.1f}")


if __name__ == "__main__":
    if sys.argv[1] == "mf3d":
        mf3d(*sys.argv[2:5])
    else:
        synth(sys.argv[2:-1], sys.argv[-1])
