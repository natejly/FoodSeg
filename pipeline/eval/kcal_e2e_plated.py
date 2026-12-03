"""End-to-end calorie scorer + oracle ladder for plated synthetic scans (runs written by eval.kcal_e2e_run).

    python -m eval.kcal_e2e_plated --root ROOT --list LIST --out OUT [--set kcalgoal] [--boot 2000]
        reads ROOT/runs/<arm>/<set>/<scene>.json, optional overlap files ROOT/ov/<arm>/<set>/<scene>.json ({"cnt": {"gid,item": n}}, eval.samlift_freed.overlap),
        and each scene's gt.json (scan dir from LIST).  Writes OUT/results.json and OUT/results.md.

TRUTH (per scored GT item): v* = gt volume_ml, m* = gt mass_g (real MetaFood3D weight x s^3), k* = gt kcal (sheet Energy x s^3).  rho* = m*/v*, c* = k*/m* (kcal per g).
A GT item is "scored" as in synth_learn.rm_match: volume > 1 mL and not off_container.  Scene truth total = sum of k* over scored GT items.

MATCHING / ACCOUNTING (the strict rule of eval.honest_metric.scene_rows; pick = best point overlap when overlap files exist, else the largest-volume member = a proxy):
  * each kept predicted item is assigned to AT MOST ONE scored GT item; its FULL prediction is scored against that GT item.
  * a scored GT item with no assigned predicted item (merged away into another item, dropped, never lifted, or the whole run failed / naming_failed / no gt_match) is MISSED:
    its predicted kcal / mass / volume = 0, per-item APE = 100 %.  Missed items stay in the per-item medians.
  * predicted items assigned to no GT item (orphan fragments, false positives, the unchosen members of a merged blob, items matched to unscored GT) are EXTRAS: they are
    NOT per-item rows, but their predicted kcal IS in the scene total (totals include every predicted item).  An item with kcal None counts 0 kcal.
  * per-scan total APE = 100 |sum of predicted kcal (every kept item) - sum k*| / sum k*.  A failed run has total 0 -> 100 %.
ORACLE SWAPS (offline, per matched item; a missed GT item and extras are not changed by a swap; masks and names change only by running another arm):
  pipeline effective density rho^ = m^/v^ (the whole mass rule: envelope, bulk density, kind), pipeline kcal per g c^ = k^/m^.
  V: v = v*  else v^;   D: rho = rho*  else rho^;   K: c = c*  else c^;   m = v rho;  k = m c.   No swap -> k = k^ exactly.  A missing pipeline quantity (item with no mass /
  kcal) stays missing -> 0 kcal unless the swap supplies it.
  Names only enter through rho and c (and the SAM 3 prompts), so with D and K oracle the name stage has no remaining effect except through the masks (arm gtnames vs vlm).
ARMS: vlm (VLM names, SAM 3), gtnames (GT names, SAM 3), gtmasks (GT names + GT masks).
LADDER: single swaps from vlm: names (gtnames), V, D, K; masks (gtmasks vs gtnames).  Cumulative: vlm, gtnames, gtmasks, +V, +VD, +VDK.
        all-oracle-except-one: all = gtmasks+VDK; except masks = gtnames+VDK; except V = gtmasks+DK; except D = gtmasks+VK; except K = gtmasks+VD.
CIs: scene-clustered bootstrap (scenes resampled with replacement) of the median; paired deltas bootstrap the median of the difference of the same unit (scene or GT item) vs the baseline config.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.honest_metric import scene_rows

SCORED_MIN_ML = 1.0


# ---------------------------------------------------------------- records
def _pred(it: dict | None):
    if it is None:
        return None
    v, m, k = it.get("volume_ml"), it.get("mass_g"), it.get("kcal")
    return {"v": None if v is None else float(v), "m": None if m is None else float(m), "k": None if k is None else float(k)}


def gt_rows(gt: dict) -> dict[int, dict]:
    out = {}
    for it in gt["items"]:
        v, m, k = float(it["volume_ml"]), it.get("mass_g"), it.get("kcal")
        if v > SCORED_MIN_ML and not it.get("off_container") and m and k is not None:
            out[int(it["id"])] = {"v": v, "m": float(m), "k": float(k), "name": it.get("name")}
    return out


def scene_record(j: dict | None, gt: dict, scene: str, ov: dict | None = None) -> dict:
    """One scene of one arm: GT rows with their assigned prediction (or None), the extras, container kind."""
    truth = gt_rows(gt)
    rec = {"scene": scene, "container": gt["container"]["kind"], "pilot": scene.startswith("s901"), "failed": False, "rows": [], "extras": []}
    items = {}
    chosen: dict[int, int] = {}
    if j is None or "error" in j or not j.get("gt_match") or not j.get("items"):
        rec["failed"] = True
    else:
        items = {int(i["id"]): i for i in j["items"]}
        rows, _ = scene_rows(j, scene, ov=ov, pick="overlap" if ov else "largest")
        for r in rows:
            if not r["missed"] and r["item"] is not None:
                chosen[int(r["gid"])] = int(r["item"])
    for gid, t in truth.items():
        it = items.get(chosen[gid]) if gid in chosen else None
        rec["rows"].append({"gid": gid, "true": t, "pred": _pred(it)})
    used = set(chosen.values())
    rec["extras"] = [_pred(it) for i, it in items.items() if i not in used]
    return rec


# ---------------------------------------------------------------- swaps
def swapped(row: dict, swaps: str = "") -> tuple[float, float, float]:
    """(v, m, k) of one GT row after the oracle swaps (subset of 'VDK').  Missed row -> (0, 0, 0)."""
    p, t = row["pred"], row["true"]
    if p is None:
        return 0.0, 0.0, 0.0
    rho_h = p["m"] / p["v"] if (p["m"] is not None and p["v"] and p["v"] > 0) else None
    c_h = p["k"] / p["m"] if (p["k"] is not None and p["m"]) else None
    v = t["v"] if "V" in swaps else p["v"]
    rho = t["m"] / t["v"] if "D" in swaps else rho_h
    c = t["k"] / t["m"] if "K" in swaps else c_h
    if not swaps:                                    # exact pipeline values (no division round trip)
        return (p["v"] or 0.0), (p["m"] or 0.0), (p["k"] or 0.0)
    m = v * rho if (v is not None and rho is not None) else None
    k = m * c if (m is not None and c is not None) else None
    return (v or 0.0), (m or 0.0), (k or 0.0)


def arm_values(recs: dict[str, dict], swaps: str = "") -> dict:
    """Per-scene totals and per-GT-item errors under the swaps.  Keys: scenes (list), tot_ape, tot_signed, items {(scene,gid): dict(k_ape, m_ape, v_ape, k_sgn, m_sgn, v_sgn)}."""
    scenes, tot_ape, tot_sgn, items = [], [], [], {}
    for sc, r in recs.items():
        tk = sum(x["true"]["k"] for x in r["rows"])
        if tk <= 0:
            continue
        pk = 0.0
        for x in r["rows"]:
            v, m, k = swapped(x, swaps)
            pk += k
            t = x["true"]
            items[(sc, x["gid"])] = {"k_ape": 100 * abs(k / t["k"] - 1), "m_ape": 100 * abs(m / t["m"] - 1), "v_ape": 100 * abs(v / t["v"] - 1),
                                     "k_sgn": 100 * (k / t["k"] - 1), "m_sgn": 100 * (m / t["m"] - 1), "v_sgn": 100 * (v / t["v"] - 1)}
        pk += sum((e["k"] or 0.0) for e in r["extras"])
        scenes.append(sc)
        tot_ape.append(100 * abs(pk / tk - 1))
        tot_sgn.append(100 * (pk / tk - 1))
    return {"scenes": scenes, "tot_ape": np.array(tot_ape), "tot_sgn": np.array(tot_sgn), "items": items}


# ---------------------------------------------------------------- bootstrap
def _groups(labels) -> list[np.ndarray]:
    labels = np.asarray(labels, object)
    u, inv = np.unique(labels, return_inverse=True)
    return [np.flatnonzero(inv == k) for k in range(len(u))]


def boot_stat(vals, labels, B: int = 2000, seed: int = 0, stat=np.median) -> tuple[float, float, float]:
    """Scene-clustered bootstrap CI of stat(vals): (point, 2.5 %, 97.5 %)."""
    vals = np.asarray(vals, float)
    if not len(vals):
        return (float("nan"),) * 3
    g = _groups(labels)
    rng = np.random.default_rng(seed)
    d = [stat(np.concatenate([vals[g[i]] for i in rng.integers(0, len(g), len(g))])) for _ in range(B)]
    return float(stat(vals)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def boot_delta(a, b, labels, B: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """Paired scene-clustered bootstrap of median(a) - median(b) (same units, same order)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not len(a):
        return (float("nan"),) * 3
    g = _groups(labels)
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(B):
        idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
        d.append(np.median(a[idx]) - np.median(b[idx]))
    return float(np.median(a) - np.median(b)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


# ---------------------------------------------------------------- report
CONFIGS = {   # name -> (arm, swaps)
    "A0 baseline (VLM names, SAM 3)": ("vlm", ""),
    "single: GT names": ("gtnames", ""),
    "single: GT volume": ("vlm", "V"),
    "single: GT density": ("vlm", "D"),
    "single: GT kcal/g": ("vlm", "K"),
    "cum 1: GT names": ("gtnames", ""),
    "cum 2: + GT masks": ("gtmasks", ""),
    "cum 3: + GT volume": ("gtmasks", "V"),
    "cum 4: + GT density": ("gtmasks", "VD"),
    "cum 5: + GT kcal/g (all oracle)": ("gtmasks", "VDK"),
    "all-oracle except masks": ("gtnames", "VDK"),
    "all-oracle except volume": ("gtmasks", "DK"),
    "all-oracle except density": ("gtmasks", "VK"),
    "all-oracle except kcal/g": ("gtmasks", "VD"),
}


def _fmt(t, nd=1) -> str:
    return f"{t[0]:.{nd}f} [{t[1]:.{nd}f}, {t[2]:.{nd}f}]"


def _fmts(t) -> str:
    return f"{t[0]:+.1f} [{t[1]:+.1f}, {t[2]:+.1f}]"


def report(arms: dict[str, dict[str, dict]], B: int = 2000) -> dict:
    """arms: arm -> {scene: scene_record}.  Scenes are intersected over the arms present for the paired parts."""
    out: dict = {"configs": {}, "groups": {}}
    have = {c: v for c, v in CONFIGS.items() if v[0] in arms}
    common = set.intersection(*(set(arms[a]) for a in {v[0] for v in have.values()})) if have else set()
    vals = {c: arm_values({s: arms[a][s] for s in sorted(common)}, sw) for c, (a, sw) in have.items()}
    base = vals.get("A0 baseline (VLM names, SAM 3)")
    for c, v in vals.items():
        keys = sorted(v["items"])
        sc = [k[0] for k in keys]
        row = {"n_scenes": len(v["scenes"]), "n_items": len(keys), "scan_total_ape": boot_stat(v["tot_ape"], v["scenes"], B),
               "item_kcal_ape": boot_stat([v["items"][k]["k_ape"] for k in keys], sc, B)}
        if base is not None and c != "A0 baseline (VLM names, SAM 3)":
            row["d_scan_total"] = boot_delta(v["tot_ape"], base["tot_ape"], v["scenes"], B)
            row["d_item_kcal"] = boot_delta([v["items"][k]["k_ape"] for k in keys], [base["items"][k]["k_ape"] for k in keys], sc, B)
        out["configs"][c] = row
    if base is not None:     # base-arm detail: volume / mass / kcal, bias, strata
        recs = {s: arms["vlm"][s] for s in sorted(common)}
        keys = sorted(base["items"])
        sc = [k[0] for k in keys]
        det = {}
        for f in ("v", "m", "k"):
            det[f + "_ape"] = boot_stat([base["items"][k][f + "_ape"] for k in keys], sc, B)
            det[f + "_signed_median"] = boot_stat([base["items"][k][f + "_sgn"] for k in keys], sc, B)
        det["scan_total_signed_median"] = boot_stat(base["tot_sgn"], base["scenes"], B)
        det["frac_scans_under_10pct"] = float(np.mean(base["tot_ape"] < 10)) if len(base["tot_ape"]) else float("nan")
        det["frac_items_under_10pct"] = float(np.mean([base["items"][k]["k_ape"] < 10 for k in keys])) if keys else float("nan")
        miss = [x["pred"] is None for r in recs.values() for x in r["rows"]]
        det["missed_gt_frac"] = float(np.mean(miss)) if miss else float("nan")
        det["extras_per_scene"] = float(np.mean([len(r["extras"]) for r in recs.values()])) if recs else float("nan")
        det["failed_scenes"] = [s for s, r in recs.items() if r["failed"]]
        out["base_detail"] = det
        for gname, sel in (("plate", lambda r: r["container"] == "plate"), ("bowl", lambda r: r["container"] != "plate"),
                           ("pilot_sparse", lambda r: r["pilot"]), ("crowded", lambda r: not r["pilot"])):
            ss = [s for s in base["scenes"] if sel(recs[s])]
            ta = np.array([base["tot_ape"][base["scenes"].index(s)] for s in ss])
            ks = [k for k in keys if k[0] in set(ss)]
            out["groups"][gname] = {"n_scenes": len(ss), "n_items": len(ks), "scan_total_ape": boot_stat(ta, ss, B),
                                    "item_kcal_ape": boot_stat([base["items"][k]["k_ape"] for k in ks], [k[0] for k in ks], B)}
    return out


def to_md(res: dict) -> str:
    L = ["| config | N scans / items | per-scan total kcal APE % | per-item kcal APE % | delta scan vs A0 | delta item vs A0 |", "|---|---|---|---|---|---|"]
    for c, r in res["configs"].items():
        L.append(f"| {c} | {r['n_scenes']} / {r['n_items']} | {_fmt(r['scan_total_ape'])} | {_fmt(r['item_kcal_ape'])} | "
                 f"{_fmts(r['d_scan_total']) if 'd_scan_total' in r else '-'} | {_fmts(r['d_item_kcal']) if 'd_item_kcal' in r else '-'} |")
    d = res.get("base_detail")
    if d:
        L += ["", "Baseline (vlm arm) detail, median APE / signed median % [95% CI]:", "", "| quantity | median APE | signed median |", "|---|---|---|"]
        for f, n in (("v", "volume"), ("m", "mass"), ("k", "kcal")):
            L.append(f"| {n} (per item) | {_fmt(d[f + '_ape'])} | {_fmts(d[f + '_signed_median'])} |")
        L.append(f"| kcal (per scan total) | see table | {_fmts(d['scan_total_signed_median'])} |")
        L += ["", f"scans under 10 %: {d['frac_scans_under_10pct']:.3f}; items under 10 %: {d['frac_items_under_10pct']:.3f}; missed GT items: {d['missed_gt_frac']:.3f}; "
              f"extras per scene: {d['extras_per_scene']:.2f}; failed scenes: {d['failed_scenes']}"]
        L += ["", "| group | N scans / items | per-scan total APE % | per-item kcal APE % |", "|---|---|---|---|"]
        for g, r in res["groups"].items():
            L.append(f"| {g} | {r['n_scenes']} / {r['n_items']} | {_fmt(r['scan_total_ape'])} | {_fmt(r['item_kcal_ape'])} |")
    return "\n".join(L) + "\n"


def load_arm(root: Path, arm: str, sset: str, scenes: dict[str, Path]) -> dict[str, dict]:
    recs = {}
    for sc, sd in scenes.items():
        f = root / "runs" / arm / sset / f"{sc}.json"
        if not f.exists():
            continue                                  # not run yet: absent, not "failed"
        j = json.loads(f.read_text())
        ovf = root / "ov" / arm / sset / f"{sc}.json"
        ov = {tuple(map(int, k.split(","))): n for k, n in json.loads(ovf.read_text())["cnt"].items()} if ovf.exists() else None
        recs[sc] = scene_record(j, json.loads((sd / "gt.json").read_text()), sc, ov)
    return recs


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--set", default="kcalgoal")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    scenes = {Path(d).name: Path(d) for _, d in (ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip())}
    arms = {arm: load_arm(a.root, arm, a.set, scenes) for arm in ("vlm", "gtnames", "gtmasks")}
    arms = {k: v for k, v in arms.items() if v}
    res = report(arms, a.boot)
    res["n_scenes_per_arm"] = {k: len(v) for k, v in arms.items()}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "results.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "results.md").write_text(to_md(res))
    print(to_md(res))


if __name__ == "__main__":
    main()
