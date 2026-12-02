"""Post-run analysis of a synthqa QA run (reads QA_DIR/<scene>.json + the scene gt.json; CPU, seconds).

    python synthqa_analyze.py QA_DIR [QA_DIR...] [--out analysis.json]

Per set: pass rate, per-check fail/warn, distributions (median/p90/max) of the item-item penetration depth
(per pair) and the floating gap (per item), 10 worst scenes, what kinds of item pairs fail B1, and whether
rejected scenes carry a different volume ground truth (volume double counted by interpenetration).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np


def pct(a):
    a = np.asarray([x for x in a if x is not None and np.isfinite(x)], float)
    return None if not len(a) else {"n": len(a), "median": float(np.median(a)), "p90": float(np.percentile(a, 90)), "max": float(a.max())}


def kind(it):
    sh = (it.get("shape") or {}).get("kind", "single")
    return "fill" if it.get("fill") else sh if sh != "single" else ("proc" if it.get("procedural") else "mesh")


def analyse(qa_dir: Path) -> dict:
    recs = [json.loads(p.read_text()) for p in sorted(qa_dir.glob("s[0-9]*.json"))]
    out = {"dir": str(qa_dir), "n": len(recs), "pass": sum(r["status"] == "pass" for r in recs)}
    out["pass_rate"] = out["pass"] / max(len(recs), 1)
    fc, wc = Counter(), Counter()
    for r in recs:
        fc.update(r["failed"]); wc.update(r["warned"])
    out["fail_by_check"], out["warn_by_check"] = dict(fc.most_common()), dict(wc.most_common())
    out["failed_only_by"] = Counter(r["failed"][0] if len(r["failed"]) == 1 else "multi" for r in recs if r["status"] == "fail").most_common()
    depth, gaps, pairkinds, rows = [], [], Counter(), []
    for r in recs:
        c = r["checks"]
        b1 = c.get("B1_item_item_depth", {})
        gt = None
        try:
            gt = json.loads((Path(r["path"]) / "gt.json").read_text())
        except Exception:      # noqa: BLE001
            pass
        kinds = {it["id"]: kind(it) for it in (gt or {}).get("items", [])}
        dbl = 0.0
        for p in b1.get("pairs", []):
            depth.append(p["depth_mm"])
            if p["depth_mm"] > 6:
                pairkinds[tuple(sorted((kinds.get(p["a"], "?"), kinds.get(p["b"], "?"))))] += 1
            dbl += p.get("overlap_ml", 0) or 0
        gaps += c.get("C1_floating", {}).get("gaps_mm", []) or []
        tot = (r.get("volume_summary") or {}).get("total_volume_ml") or np.nan
        rows.append({"scene": r["scene"], "status": r["status"], "n_items": r["n_items"], "total_ml": tot, "overlap_ml": dbl,
                     "overlap_frac_total": dbl / tot if tot == tot and tot > 0 else None,
                     "b1_fail": c.get("B1_item_item_depth", {}).get("status") == "fail",
                     "mean_item_ml": tot / max(r["n_items"], 1) if tot == tot else None,
                     "env_ratio": float(np.nanmedian([i.get("envelope_ratio") or np.nan for i in (r.get("volume_summary") or {}).get("per_item", [])] or [np.nan]))})
    out["b1_pair_depth_mm"], out["floating_gap_mm"] = pct(depth), pct(gaps)
    out["b1_depth_scene_mm"] = pct([r["checks"].get("B1_item_item_depth", {}).get("value") for r in recs])
    out["b1_fail_pair_kinds"] = [(list(k), n) for k, n in pairkinds.most_common(12)]
    out["worst10"] = [{"scene": r["scene"], "failed": r["failed"], "msgs": [r["checks"][k]["msg"][:110] for k in r["failed"]]}
                      for r in sorted(recs, key=lambda r: -len(r["failed"]))[:10]]
    vb = {}
    for tag, sel in [("passed", lambda x: x["status"] == "pass"), ("rejected", lambda x: x["status"] == "fail"),
                     ("b1_failed", lambda x: x["b1_fail"]), ("b1_ok", lambda x: not x["b1_fail"])]:
        s = [x for x in rows if sel(x)]
        f = lambda k: [x[k] for x in s if x[k] is not None and x[k] == x[k]]       # noqa: E731
        vb[tag] = {"n": len(s), "total_ml_median": float(np.median(f("total_ml"))) if f("total_ml") else None,
                   "mean_item_ml_median": float(np.median(f("mean_item_ml"))) if f("mean_item_ml") else None,
                   "n_items_mean": float(np.mean([x["n_items"] for x in s])) if s else None,
                   "overlap_ml_median": float(np.median(f("overlap_ml"))) if f("overlap_ml") else None,
                   "overlap_frac_total_median": float(np.median(f("overlap_frac_total"))) if f("overlap_frac_total") else None,
                   "overlap_frac_total_mean": float(np.mean(f("overlap_frac_total"))) if f("overlap_frac_total") else None,
                   "env_ratio_median": float(np.median(f("env_ratio"))) if f("env_ratio") else None}
    out["volume_by_group"] = vb
    out["rows"] = rows
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    allr = [analyse(Path(d)) for d in a.dirs]
    for r in allr:
        print("=====", r["dir"], f"{r['pass']}/{r['n']} pass ({100 * r['pass_rate']:.0f}%)")
        for k in ("fail_by_check", "warn_by_check", "failed_only_by", "b1_pair_depth_mm", "b1_depth_scene_mm", "floating_gap_mm", "b1_fail_pair_kinds", "volume_by_group"):
            print(k, json.dumps(r[k]))
        for w in r["worst10"]:
            print("  worst", w["scene"], w["failed"], w["msgs"])
    if a.out:
        Path(a.out).write_text(json.dumps(allr, indent=1))


if __name__ == "__main__":
    main()
