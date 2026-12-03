"""End-to-end calorie scorer + oracle ladder for plated synthetic scans (runs written by eval.kcal_e2e_run).

    python -m eval.kcal_e2e_plated --root ROOT --list LIST --out OUT [--set kcalgoal] [--boot 2000]
        reads ROOT/runs/<arm>/<set>/<scene>.json, optional overlap files ROOT/ov/<arm>/<set>/<scene>.json ({"cnt": {"gid,item": n}}, eval.samlift_freed.overlap),
        and each scene's gt.json (scan dir from LIST).  Writes OUT/results.json and OUT/results.md.

TRUTH (per scored GT item): v* = gt volume_ml, m* = gt mass_g (real MetaFood3D weight x s^3), k* = gt kcal (sheet Energy x s^3).  rho* = m*/v*, c* = k*/m* (kcal per g).
A GT item is "scored" as in synth_learn.rm_match: volume > 1 mL and not off_container.  Scene truth total = sum of k* over scored GT items.

MATCHING / ACCOUNTING (honest_metric's strict rule, re-implemented here so that fragments are handled; pick = best point overlap when overlap files exist, else a proxy):
  * step 1: each kept predicted item that owns scored GT items is assigned to AT MOST ONE of them (best overlap IoU, else the largest GT volume); its FULL prediction is scored against it.
  * step 2: when several kept items (fragments) are assigned to the same GT item, the ROW is the one with the largest overlap with it (no overlap files: the largest predicted volume).
    The other fragments of that GT item are "absorbed": no per-item row.  Their predicted kcal / volume ARE in the scan total with no swap (a user sees them), but under an
    oracle swap that sets the item's volume or density (V or D) they are dropped from the total (the row is then repriced to the whole true item, so counting them again
    would double count); under a K-only swap they are repriced with the true kcal per g.
  * a scored GT item with no assigned predicted item (merged away into another item, dropped, never lifted, or the whole run failed / naming_failed / no gt_match) is MISSED:
    its predicted kcal / mass / volume = 0, per-item APE = 100 %.  Missed items stay in the per-item medians.
  * predicted items assigned to no GT item (orphan fragments, false positives, the unchosen members of a merged blob, items matched to unscored GT) are EXTRAS: they are
    NOT per-item rows, but their predicted kcal IS in the scene total (totals include every predicted item).  An item with kcal None counts 0 kcal.
  * VOLUME metrics use every scored GT item (v* exists for all).  MASS / KCAL metrics need m*, k*: a scene with any scored GT item lacking them (e.g. procedural leaves) is EXCLUDED
    from all mass / kcal numbers (its predictions would otherwise inflate the total against an incomplete truth); `n_scenes_truth_incomplete` is reported.  Volume totals = sum of
    predicted volume_ml over every kept item vs sum v*.
  * per-scan total APE = 100 |sum of predicted kcal (every kept item) - sum k*| / sum k*.  A failed run has total 0 -> 100 %.
ORACLE SWAPS (offline, per matched item; a missed GT item and extras are not changed by a swap; masks and names change only by running another arm):
  pipeline effective density rho^ = m^/v^ (the whole mass rule: envelope, bulk density, kind), pipeline kcal per g c^ = k^/m^.
  V: v = v*  else v^;   D: rho = rho*  else rho^;   K: c = c*  else c^;   m = v rho;  k = m c.   No swap -> k = k^ exactly.  A missing pipeline quantity (item with no mass /
  kcal) stays missing -> 0 kcal unless the swap supplies it.
  Names only enter through rho and c (and the SAM 3 prompts), so with D and K oracle the name stage has no remaining effect except through the masks (arm gtnames vs vlm).
ARMS: vlm (VLM names, SAM 3), gtnames (GT names, SAM 3), gtmasks (GT names + GT masks).
LADDER: single swaps from vlm: names (gtnames), V, D, K; masks (gtmasks vs gtnames).  Cumulative: vlm, gtnames, gtmasks, +V, +VD, +VDK.
        all-oracle-except-one: all = gtmasks+VDK; except masks = gtnames+VDK; except V = gtmasks+DK; except D = gtmasks+VK; except K = gtmasks+VD.
CIs: scene-clustered bootstrap (scenes resampled with replacement) of the median; paired deltas are the scene-clustered bootstrap of median(config) - median(baseline) over the same units (scenes or GT items), i.e. a difference of medians, not a median of differences.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

SCORED_MIN_ML = 1.0


# ---------------------------------------------------------------- records
def _pred(it: dict | None):
    if it is None:
        return None
    v, m, k = it.get("volume_ml"), it.get("mass_g"), it.get("kcal")
    return {"v": None if v is None else float(v), "m": None if m is None else float(m), "k": None if k is None else float(k)}


def gt_rows(gt: dict) -> tuple[dict[int, dict], bool]:
    """(scored GT items {id: {v, m, k, name}}, kcal_ok).  m / k are None for an item without them; kcal_ok False if any scored item lacks m or k."""
    out, ok = {}, True
    for it in gt["items"]:
        v = float(it["volume_ml"])
        if v > SCORED_MIN_ML and not it.get("off_container"):
            m, k = it.get("mass_g"), it.get("kcal")
            ok = ok and bool(m) and k is not None
            out[int(it["id"])] = {"v": v, "m": float(m) if m else None, "k": float(k) if k is not None else None, "name": it.get("name")}
    return out, ok


def assign(j: dict, truth: dict, ov: dict | None) -> tuple[dict[int, int], dict[int, list[int]]]:
    """-> (row item per GT id, absorbed fragment item ids per GT id).  See the module docstring (steps 1 and 2)."""
    m = j["gt_match"]
    its = {int(k): v for k, v in m["items"].items()}
    vol = {int(i["id"]): float(i.get("volume_ml") or 0.0) for i in j["items"]}
    gvol = {int(g["id"]): float(g["volume_ml"]) for g in m["gt_items"]}
    n_g, n_i = {}, {}
    for (g, i), n in (ov or {}).items():
        n_g[g] = n_g.get(g, 0) + n
        n_i[i] = n_i.get(i, 0) + n
    pick: dict[int, int] = {}                     # item -> GT
    for i, it in its.items():
        mem = [g for g in it.get("gt_ids", []) if g in truth]
        if not mem or i not in vol:
            continue
        if len(mem) == 1:
            pick[i] = mem[0]
        elif ov:
            pick[i] = max(mem, key=lambda x: (ov.get((x, i), 0) / max(n_g.get(x, 0) + n_i.get(i, 0) - ov.get((x, i), 0), 1), gvol.get(x, 0.0)))
        else:
            pick[i] = max(mem, key=lambda x: gvol.get(x, 0.0))
    by_g: dict[int, list[int]] = {}
    for i, g in pick.items():
        by_g.setdefault(g, []).append(i)
    row, frag = {}, {}
    for g, cand in by_g.items():
        key = (lambda i: (ov.get((g, i), 0), vol[i])) if ov else (lambda i: (vol[i], 0))
        best = max(cand, key=key)
        row[g], frag[g] = best, [i for i in cand if i != best]
    return row, frag


def scene_record(j: dict | None, gt: dict, scene: str, ov: dict | None = None) -> dict:
    """One scene of one arm: GT rows with their assigned prediction (or None), absorbed fragments per GT row, extras, container kind."""
    truth, kcal_ok = gt_rows(gt)
    rec = {"scene": scene, "container": gt["container"]["kind"], "pilot": scene.startswith("s901"), "failed": False, "kcal_ok": kcal_ok, "rows": [], "extras": []}
    items, row, frag = {}, {}, {}
    if j is None or "error" in j or not j.get("gt_match") or not j.get("items"):
        rec["failed"] = True
    else:
        items = {int(i["id"]): i for i in j["items"]}
        row, frag = assign(j, truth, ov)
    for gid, t in truth.items():
        it = items.get(row[gid]) if gid in row else None
        rec["rows"].append({"gid": gid, "true": t, "pred": _pred(it), "frags": [_pred(items[i]) for i in frag.get(gid, [])]})
    used = set(row.values()) | {i for v in frag.values() for i in v}
    rec["extras"] = [_pred(it) for i, it in items.items() if i not in used]
    return rec


# ---------------------------------------------------------------- swaps
def swapped(row: dict, swaps: str = "") -> tuple[float, float, float]:
    """(v, m, k) of one GT row after the oracle swaps (subset of 'VDK').  Missed row -> (0, 0, 0).  Needs m*, k* only for the swaps that use them."""
    p, t = row["pred"], row["true"]
    if p is None:
        return 0.0, 0.0, 0.0
    if not swaps:                                    # exact pipeline values (no division round trip)
        return (p["v"] or 0.0), (p["m"] or 0.0), (p["k"] or 0.0)
    rho_h = p["m"] / p["v"] if (p["m"] is not None and p["v"] and p["v"] > 0) else None
    c_h = p["k"] / p["m"] if (p["k"] is not None and p["m"]) else None
    v = t["v"] if "V" in swaps else p["v"]
    rho = (t["m"] / t["v"] if t["m"] else None) if "D" in swaps else rho_h      # truth without m*, k* (kcal_ok False scenes): None, never used
    c = (t["k"] / t["m"] if (t["m"] and t["k"] is not None) else None) if "K" in swaps else c_h
    m = v * rho if (v is not None and rho is not None) else None
    k = m * c if (m is not None and c is not None) else None
    return (v or 0.0), (m or 0.0), (k or 0.0)


def frag_kcal(row: dict, swaps: str) -> float:
    """Predicted kcal of the absorbed fragments of a GT row under the swaps: kept as predicted with no swap, dropped under V or D (the row already stands for the whole
    true item), repriced with the true kcal per g under K only."""
    if not row["frags"] or ("V" in swaps or "D" in swaps):
        return 0.0
    if "K" in swaps:
        c = row["true"]["k"] / row["true"]["m"]
        return sum((f["m"] or 0.0) * c for f in row["frags"])
    return sum((f["k"] or 0.0) for f in row["frags"])


def arm_values(recs: dict[str, dict], swaps: str = "") -> dict:
    """Per-scene totals and per-GT-item errors under the swaps.  Volume fields use every scene; mass / kcal fields only scenes with kcal_ok.
    scenes_v / scenes_k, tot_v_ape / tot_v_sgn (volume), tot_ape / tot_sgn (kcal), items {(scene, gid): {v_*, [m_*, k_*]}}, names {(scene, gid): name}."""
    out = {"scenes_v": [], "scenes_k": [], "tot_v_ape": [], "tot_v_sgn": [], "tot_ape": [], "tot_sgn": [], "items": {}, "names": {}}
    for sc, r in recs.items():
        if not r["rows"]:
            continue
        tv = sum(x["true"]["v"] for x in r["rows"])
        pv = sum(swapped(x, swaps)[0] if swaps else (x["pred"]["v"] or 0.0 if x["pred"] else 0.0) for x in r["rows"])
        pv += sum((f["v"] or 0.0) for x in r["rows"] for f in x["frags"]) if not ("V" in swaps) else 0.0
        pv += sum((e["v"] or 0.0) for e in r["extras"])
        out["scenes_v"].append(sc)
        out["tot_v_ape"].append(100 * abs(pv / tv - 1))
        out["tot_v_sgn"].append(100 * (pv / tv - 1))
        tk = sum(x["true"]["k"] for x in r["rows"]) if r["kcal_ok"] else 0.0
        pk = 0.0
        for x in r["rows"]:
            v, m, k = swapped(x, swaps) if r["kcal_ok"] or not swaps else swapped(x, "")
            t = x["true"]
            it = {"v_ape": 100 * abs(v / t["v"] - 1), "v_sgn": 100 * (v / t["v"] - 1)}
            if r["kcal_ok"]:
                pk += k + frag_kcal(x, swaps)
                it.update(m_ape=100 * abs(m / t["m"] - 1), k_ape=100 * abs(k / t["k"] - 1), m_sgn=100 * (m / t["m"] - 1), k_sgn=100 * (k / t["k"] - 1))
            out["items"][(sc, x["gid"])] = it
            out["names"][(sc, x["gid"])] = t["name"]
        if r["kcal_ok"] and tk > 0:
            pk += sum((e["k"] or 0.0) for e in r["extras"])
            out["scenes_k"].append(sc)
            out["tot_ape"].append(100 * abs(pk / tk - 1))
            out["tot_sgn"].append(100 * (pk / tk - 1))
    for k in ("tot_v_ape", "tot_v_sgn", "tot_ape", "tot_sgn"):
        out[k] = np.array(out[k])
    return out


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


VOL_CONFIGS = {"V0 baseline (VLM names, SAM 3)": "vlm", "V1 GT names": "gtnames", "V2 GT names + GT masks": "gtmasks"}


def _items_of(v: dict, field: str, keys):
    return [v["items"][k][field] for k in keys]


def report(arms: dict[str, dict[str, dict]], B: int = 2000) -> dict:
    """arms: arm -> {scene: scene_record}.  Scenes are intersected over the arms present for the paired parts."""
    out: dict = {"volume_ladder": {}, "configs": {}, "groups": {}}
    base_v = None
    vcommon = set.intersection(*(set(arms[a]) for a in VOL_CONFIGS.values() if a in arms)) if "vlm" in arms else set()
    vv = {c: arm_values({s: arms[a][s] for s in sorted(vcommon)}, "") for c, a in VOL_CONFIGS.items() if a in arms}
    base_v = vv.get("V0 baseline (VLM names, SAM 3)")
    for c, v in vv.items():
        keys = sorted(v["items"])
        sc = [k[0] for k in keys]
        row = {"n_scenes": len(v["scenes_v"]), "n_items": len(keys), "scan_total_vol_ape": boot_stat(v["tot_v_ape"], v["scenes_v"], B),
               "item_vol_ape": boot_stat(_items_of(v, "v_ape", keys), sc, B), "item_vol_signed": boot_stat(_items_of(v, "v_sgn", keys), sc, B),
               "scan_total_vol_signed": boot_stat(v["tot_v_sgn"], v["scenes_v"], B)}
        if base_v is not None and c != "V0 baseline (VLM names, SAM 3)":
            row["d_scan_total"] = boot_delta(v["tot_v_ape"], base_v["tot_v_ape"], v["scenes_v"], B)
            row["d_item"] = boot_delta(_items_of(v, "v_ape", keys), _items_of(base_v, "v_ape", keys), sc, B)
        out["volume_ladder"][c] = row
    if base_v is not None:      # per GT name (baseline arm): n items, median volume APE and signed median; names with >= 3 items get a CI
        by: dict = {}
        for k, n in base_v["names"].items():
            by.setdefault(n, []).append(k)
        out["per_name_volume"] = {n: {"n_items": len(ks), "median_ape": float(np.median(_items_of(base_v, "v_ape", ks))),
                                      "median_signed": float(np.median(_items_of(base_v, "v_sgn", ks)))} for n, ks in sorted(by.items(), key=lambda t: -len(t[1]))}
    have = {c: v for c, v in CONFIGS.items() if v[0] in arms}
    kscenes = {a: {s for s, r in arms[a].items() if r["kcal_ok"]} for a in arms}
    out["n_scenes_truth_incomplete"] = {a: sum(not r["kcal_ok"] for r in arms[a].values()) for a in arms}
    common = set.intersection(*(kscenes[a] for a in {v[0] for v in have.values()})) & set.intersection(*(set(arms[a]) for a in {v[0] for v in have.values()})) if have else set()
    vals = {c: arm_values({s: arms[a][s] for s in sorted(common)}, sw) for c, (a, sw) in have.items()}
    base = vals.get("A0 baseline (VLM names, SAM 3)")
    for c, v in vals.items():
        keys = sorted(v["items"])
        sc = [k[0] for k in keys]
        row = {"n_scenes": len(v["scenes_k"]), "n_items": len(keys), "scan_total_ape": boot_stat(v["tot_ape"], v["scenes_k"], B),
               "item_kcal_ape": boot_stat(_items_of(v, "k_ape", keys), sc, B)}
        if base is not None and c != "A0 baseline (VLM names, SAM 3)":
            row["d_scan_total"] = boot_delta(v["tot_ape"], base["tot_ape"], v["scenes_k"], B)
            row["d_item_kcal"] = boot_delta(_items_of(v, "k_ape", keys), _items_of(base, "k_ape", keys), sc, B)
        out["configs"][c] = row
    if base is not None:     # base-arm detail: mass / kcal, bias, strata
        recs = {s: arms["vlm"][s] for s in sorted(common)}
        keys = sorted(base["items"])
        sc = [k[0] for k in keys]
        det = {}
        for f in ("m", "k"):
            det[f + "_ape"] = boot_stat(_items_of(base, f + "_ape", keys), sc, B)
            det[f + "_signed_median"] = boot_stat(_items_of(base, f + "_sgn", keys), sc, B)
        det["scan_total_signed_median"] = boot_stat(base["tot_sgn"], base["scenes_k"], B)
        det["frac_scans_under_10pct"] = float(np.mean(base["tot_ape"] < 10)) if len(base["tot_ape"]) else float("nan")
        det["frac_items_under_10pct"] = float(np.mean([base["items"][k]["k_ape"] < 10 for k in keys])) if keys else float("nan")
    allr = {s: r for s, r in arms.get("vlm", {}).items()}
    miss = [x["pred"] is None for r in allr.values() for x in r["rows"]]
    det_all = {"missed_gt_frac": float(np.mean(miss)) if miss else float("nan"),
               "extras_per_scene": float(np.mean([len(r["extras"]) for r in allr.values()])) if allr else float("nan"),
               "absorbed_fragments_per_scene": float(np.mean([sum(len(x["frags"]) for x in r["rows"]) for r in allr.values()])) if allr else float("nan"),
               "failed_scenes": [s for s, r in allr.items() if r["failed"]]}
    if base is not None:
        det.update(det_all)
        out["base_detail"] = det
    else:
        out["base_detail"] = det_all
    if base_v is not None:
        vrecs = {s: arms["vlm"][s] for s in sorted(vcommon)}
        for gname, sel in (("plate", lambda r: r["container"] == "plate"), ("bowl", lambda r: r["container"] != "plate"),
                           ("pilot_sparse", lambda r: r["pilot"]), ("crowded", lambda r: not r["pilot"])):
            ss = [s for s in base_v["scenes_v"] if sel(vrecs[s])]
            ta = np.array([base_v["tot_v_ape"][base_v["scenes_v"].index(s)] for s in ss])
            ks = [k for k in sorted(base_v["items"]) if k[0] in set(ss)]
            g = {"n_scenes": len(ss), "n_items": len(ks), "scan_total_vol_ape": boot_stat(ta, ss, B),
                 "item_vol_ape": boot_stat(_items_of(base_v, "v_ape", ks), [k[0] for k in ks], B)}
            if base is not None:
                sk = [s for s in ss if s in set(base["scenes_k"])]
                tk = np.array([base["tot_ape"][base["scenes_k"].index(s)] for s in sk])
                kk = [k for k in sorted(base["items"]) if k[0] in set(sk)]
                g["scan_total_kcal_ape"] = boot_stat(tk, sk, B)
                g["item_kcal_ape"] = boot_stat(_items_of(base, "k_ape", kk), [k[0] for k in kk], B)
            out["groups"][gname] = g
    return out


def to_md(res: dict) -> str:
    L = ["VOLUME ladder (no oracle swap on volume itself; arms swap the upstream stages).  median APE % [95 % scene-clustered CI]; deltas are vs V0 (difference of medians)", "",
         "| config | N scans / items | per-scan total volume APE | per-item volume APE | per-item signed median | delta scan | delta item |", "|---|---|---|---|---|---|---|"]
    for c, r in res["volume_ladder"].items():
        L.append(f"| {c} | {r['n_scenes']} / {r['n_items']} | {_fmt(r['scan_total_vol_ape'])} | {_fmt(r['item_vol_ape'])} | {_fmts(r['item_vol_signed'])} | "
                 f"{_fmts(r['d_scan_total']) if 'd_scan_total' in r else '-'} | {_fmts(r['d_item']) if 'd_item' in r else '-'} |")
    if res.get("per_name_volume"):
        L += ["", "Per GT name, baseline arm (volume):", "", "| name | n items | median APE % | median signed % |", "|---|---|---|---|"]
        for n, r in res["per_name_volume"].items():
            L.append(f"| {n} | {r['n_items']} | {r['median_ape']:.1f} | {r['median_signed']:+.1f} |")
    L += ["", f"scenes excluded from mass/kcal (truth incomplete): {res.get('n_scenes_truth_incomplete')}", "",
          "MASS / KCAL ladder:", "", "| config | N scans / items | per-scan total kcal APE % | per-item kcal APE % | delta scan vs A0 | delta item vs A0 |", "|---|---|---|---|---|---|"]
    for c, r in res["configs"].items():
        L.append(f"| {c} | {r['n_scenes']} / {r['n_items']} | {_fmt(r['scan_total_ape'])} | {_fmt(r['item_kcal_ape'])} | "
                 f"{_fmts(r['d_scan_total']) if 'd_scan_total' in r else '-'} | {_fmts(r['d_item_kcal']) if 'd_item_kcal' in r else '-'} |")
    d = res.get("base_detail") or {}
    if "k_ape" in d:
        L += ["", "Baseline (vlm arm) mass / kcal, median APE / signed median % [95% CI]:", "", "| quantity | median APE | signed median |", "|---|---|---|"]
        for f, n in (("m", "mass"), ("k", "kcal")):
            L.append(f"| {n} (per item) | {_fmt(d[f + '_ape'])} | {_fmts(d[f + '_signed_median'])} |")
        L.append(f"| kcal (per scan total) | see table | {_fmts(d['scan_total_signed_median'])} |")
        L.append(f"\nscans under 10 % kcal: {d['frac_scans_under_10pct']:.3f}; items under 10 % kcal: {d['frac_items_under_10pct']:.3f}")
    if d:
        L.append(f"\nmissed GT items: {d['missed_gt_frac']:.3f}; extras per scene: {d['extras_per_scene']:.2f}; absorbed fragments per scene: {d['absorbed_fragments_per_scene']:.2f}; failed scenes: {d['failed_scenes']}")
    L += ["", "| group (baseline arm) | N scans / items | per-scan volume APE | per-item volume APE | per-scan kcal APE | per-item kcal APE |", "|---|---|---|---|---|---|"]
    for g, r in res["groups"].items():
        L.append(f"| {g} | {r['n_scenes']} / {r['n_items']} | {_fmt(r['scan_total_vol_ape'])} | {_fmt(r['item_vol_ape'])} | "
                 f"{_fmt(r['scan_total_kcal_ape']) if 'scan_total_kcal_ape' in r else '-'} | {_fmt(r['item_kcal_ape']) if 'item_kcal_ape' in r else '-'} |")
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
