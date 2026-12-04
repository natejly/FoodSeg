"""Family M tables (docs/FAMILY_M.md): automatic versus masks-first, from the row CSVs of `eval.frozen_score rows` of the automatic root and of the M root of the SAME scenes.  CPU, local, no GT.

    python -m eval.famm_table dev   --auto DIR_A --m DIR_M --out OUT [--boot 10000] [--title T]     paired tables: absolute, M minus automatic per arm, primary contrasts per family, refinement / carve decisions
    python -m eval.famm_table repro --new DIR --ref DIR [--arms BASE,CAP,SEG,FROZEN1]               the automatic re-run reproduces the committed rows (item volumes, names, kcal)
    python -m eval.famm_table real  --auto ROOT_A --m ROOT_M --truth data/demo_truth.json --out OUT [--ref results/frozen/real/real_table.json]   the two real scans, N = 4, report only
    python -m eval.famm_table cells --auto ROOT_A --m ROOT_M --out OUT [--arms ...]                  per (arm, scene) cell: which fields of the run JSON differ, by class (famm_run.compare_runs)

Statistics are those of the frozen scorer, IMPORTED (eval.frozen_score.absolute / contrast / boot1 / boot2): scene-clustered percentile bootstrap, B = 10 000, np.random.default_rng(0) afresh per statistic,
paired by (scene, item); a difference is "arm of the claim minus comparator" (negative APE = better).  Nothing is adjusted or labelled (docs/CONFIRM_PREREG.md B15: exploratory).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import frozen_score as FS

ARMS = ("BASE", "CAP", "SEG", "FROZEN1")
CAPTURE = {"BASE": "stock", "CAP": "T2", "SEG": "stock", "FROZEN1": "T2"}
PRIMARY = ("FROZEN1", "BASE")                                   # C1, the pre-registered contrast of the primary family
FAMILY_CONTRASTS = {"C1": ("FROZEN1", "BASE"), "C2": ("CAP", "BASE"), "C3": ("SEG", "BASE"), "C4": ("FROZEN1", "CAP"), "C5": ("FROZEN1", "SEG")}


def load(d: Path) -> tuple[list[dict], list[dict]]:
    return FS.read_csv(Path(d) / "rows_items.csv"), FS.read_csv(Path(d) / "rows_scenes.csv")


def combine(auto: tuple, m: tuple, arms=ARMS) -> FS.Rows:
    """Rows with the automatic arms under their own names and the M arms as <arm>_M.  The two families must hold the same (arm, scene, item) rows: a different scene set is an error, never a quiet intersection."""
    ka = {(r["arm"], r["scene"], r["gid"]) for r in auto[0] if r["arm"] in arms}
    km = {(r["arm"], r["scene"], r["gid"]) for r in m[0] if r["arm"] in arms}
    if ka != km:
        raise SystemExit(f"FATAL: the automatic rows and the M rows are not the same (arm, scene, item) rows: {len(ka - km)} only automatic (e.g. {sorted(ka - km)[:3]}), {len(km - ka)} only M (e.g. {sorted(km - ka)[:3]})")
    items = [r for r in auto[0] if r["arm"] in arms] + [{**r, "arm": r["arm"] + "_M"} for r in m[0] if r["arm"] in arms]
    scenes = [r for r in auto[1] if r["arm"] in arms] + [{**r, "arm": r["arm"] + "_M"} for r in m[1] if r["arm"] in arms]
    return FS.Rows(items, scenes)


def _kcal_signed_paired(R: FS.Rows, b: str, a: str, B: int) -> dict:
    x, sc = R.scene_vec(b, "tot_k_sgn", "kcal_pop")
    y, _ = R.scene_vec(a, "tot_k_sgn", "kcal_pop")
    ok = ~(np.isnan(x) | np.isnan(y))
    return FS.boot2(x[ok], y[ok], sc[ok], np.median, B)


def _diff_of_contrasts(R: FS.Rows, B: int) -> dict:
    """(FROZEN1_M - BASE_M) - (FROZEN1 - BASE) on the median item APE, the four arms resampled jointly by scene (the same construction as the scorer's C8)."""
    f, sc = R.item_vec("FROZEN1", "ape")
    b, _ = R.item_vec("BASE", "ape")
    fm, _ = R.item_vec("FROZEN1_M", "ape")
    bm, _ = R.item_vec("BASE_M", "ape")
    g = FS._groups(sc)
    rng = np.random.default_rng(0)
    d = np.empty(B)
    for k in range(B):
        idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
        d[k] = (np.median(fm[idx]) - np.median(bm[idx])) - (np.median(f[idx]) - np.median(b[idx]))
    point = float((np.median(fm) - np.median(bm)) - (np.median(f) - np.median(b)))
    return {"point": point, "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)), "n": int(len(f)), "n_scenes": len(g)}


def decisions(auto_scenes: list[dict], m_scenes: list[dict], auto_items: list[dict], m_items: list[dict], arm: str) -> dict:
    """How often the refinement decision (refine_mode 'refine' = accepted, 'refused' / 'none' = not) differs between the automatic order and the M order; how the carve gate agrees; how many items move by > 2 %."""
    a = {r["scene"]: r for r in auto_scenes if r["arm"] == arm}
    m = {r["scene"]: r for r in m_scenes if r["arm"] == arm}
    scenes = sorted(set(a) & set(m))
    acc = lambda r: r.get("refine_mode") == "refine"                                       # noqa: E731
    cnt = lambda rows, key: {k: sum(1 for s in scenes if (rows[s].get(key) or "(none)") == k) for k in sorted({(rows[s].get(key) or "(none)") for s in scenes})}   # noqa: E731
    flips = [s for s in scenes if acc(a[s]) != acc(m[s])]
    carve_diff = [s for s in scenes if (a[s].get("carve_used") or "") != (m[s].get("carve_used") or "")]
    ia = {(r["scene"], r["gid"]): r for r in auto_items if r["arm"] == arm}
    im = {(r["scene"], r["gid"]): r for r in m_items if r["arm"] == arm}
    both = [k for k in ia if k in im and int(ia[k]["found"]) and int(im[k]["found"]) and float(ia[k]["V_hat"]) > 0]
    ch = np.array([100.0 * (float(im[k]["V_hat"]) / float(ia[k]["V_hat"]) - 1.0) for k in both])
    by_scene = {}
    for k, c in zip(both, ch):
        by_scene.setdefault(k[0], []).append(round(float(c), 2))
    gain = lambda r, k: None if r.get(k) in ("", None) else float(r[k])                    # noqa: E731
    out = {"arm": arm, "capture": CAPTURE[arm], "n_scenes": len(scenes), "auto_refine_mode": cnt(a, "refine_mode"), "m_refine_mode": cnt(m, "refine_mode"),
           "n_flip": len(flips), "share_flip": len(flips) / max(len(scenes), 1), "flip_scenes": flips,
           "flip_refused_to_refined": [s for s in flips if acc(m[s])], "flip_refined_to_refused": [s for s in flips if acc(a[s])],
           "flip_detail": {s: {"auto": [a[s].get("refine_mode"), gain(a[s], "refine_gain_all"), gain(a[s], "refine_gain_obj")], "m": [m[s].get("refine_mode"), gain(m[s], "refine_gain_all"), gain(m[s], "refine_gain_obj")],
                              "item_change_pct": by_scene.get(s, [])} for s in flips},
           "auto_carve_used": cnt(a, "carve_used"), "m_carve_used": cnt(m, "carve_used"), "carve_disagree_scenes": carve_diff, "carve_agree": len(scenes) - len(carve_diff),
           "n_items_both_found": int(len(both)), "n_items_abs_change_gt_2pct": int((np.abs(ch) > 2.0).sum()) if len(ch) else 0,
           "item_change_pct": ({"median": float(np.median(ch)), "q25": float(np.percentile(ch, 25)), "q75": float(np.percentile(ch, 75)), "p10": float(np.percentile(ch, 10)), "p90": float(np.percentile(ch, 90)),
                                "min": float(ch.min()), "max": float(ch.max())} if len(ch) else {}),
           "names_changed_items": int(sum(1 for k in ia if k in im and ia[k]["pred_name"] != im[k]["pred_name"])),
           "found_changed_items": int(sum(1 for k in ia if k in im and ia[k]["found"] != im[k]["found"])),
           "n_items_changing_scene_set_without_flip": int(sum(1 for s in scenes if s not in flips and any(abs(c) > 2.0 for c in by_scene.get(s, []))))}
    return out


def dev_report(auto: tuple, m: tuple, B: int) -> dict:
    R = combine(auto, m)
    out: dict = {"B": B, "arms": R.arms, "absolute": {a: FS.absolute(R, a, B) for a in R.arms}, "paired_m_minus_auto": {}, "family_contrasts": {"automatic": {}, "M": {}}, "decisions": {}}
    for arm in ARMS:
        c = FS.contrast(R, arm + "_M", arm, B)
        c["per_plate_kcal_signed"] = _kcal_signed_paired(R, arm + "_M", arm, B)
        out["paired_m_minus_auto"][arm] = c
        out["decisions"][arm] = decisions(auto[1], m[1], auto[0], m[0], arm)
    for cid, (b, a) in FAMILY_CONTRASTS.items():
        out["family_contrasts"]["automatic"][cid] = FS.contrast(R, b, a, B)
        out["family_contrasts"]["M"][cid] = FS.contrast(R, b + "_M", a + "_M", B)
    out["primary_difference_of_contrasts"] = _diff_of_contrasts(R, B)
    out["n_scenes"] = out["absolute"]["BASE"]["n_scenes"]
    out["n_items"] = out["absolute"]["BASE"]["n_items"]
    return out


# ------------------------------------------------------------------------------------------------------------------------------ markdown
def _ci(t, nd=1):
    return "n/a" if t is None or any(x != x for x in t) else f"{t[0]:.{nd}f} [{t[1]:.{nd}f}, {t[2]:.{nd}f}]"


def _d(d, nd=1, scale=1.0):
    return "n/a" if not d or d.get("point") != d.get("point") else f"{scale * d['point']:+.{nd}f} [{scale * d['lo']:+.{nd}f}, {scale * d['hi']:+.{nd}f}]"


def dev_md(S: dict, title: str) -> str:
    L = [f"# {title}", "", f"Scene-clustered percentile bootstrap, B = {S['B']}, seed 0 per statistic, paired by (scene, item); the statistics are the frozen scorer's. {S['n_scenes']} scenes, {S['n_items']} scored items. "
         "Exploratory (docs/CONFIRM_PREREG.md B15): no label, no adjustment.", ""]
    L += ["## Absolute (automatic order | masks-first order M)", "",
          "| arm | capture | order | median APE % | median signed % (found) | median signed % (all) | per-plate kcal APE % | per-plate kcal signed % | RNRI price % | extras / scene | crashed |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        for suf, lab in (("", "automatic"), ("_M", "M")):
            x = S["absolute"][arm + suf]
            L.append(f"| {arm} | {CAPTURE[arm]} | {lab} | {_ci(x['median_ape'])} | {_ci(x['median_signed_found'])} | {_ci(x['median_signed_all'])} | {_ci(x['per_plate_kcal_ape'])} | {_ci(x['per_plate_kcal_signed'])} | "
                     f"{100 * x['rnri_price'][0]:.1f} | {x['extras_per_scene']:.2f} | {x['crashed_scenes']} |")
    L += ["", "## M minus automatic, paired (scene-clustered 95 % CI; difference of medians)", "",
          "| arm | median APE (points) | median signed error, all items (points) | per-scan volume APE (points) | per-plate kcal APE (points) | per-plate kcal signed (points) | RNRI price (pp) | items better / worse (APE) |", "|---|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        c = S["paired_m_minus_auto"][arm]
        pp = lambda d: "n/a" if d["point"] != d["point"] else f"{100 * d['point']:+.1f} [{100 * d['lo']:+.1f}, {100 * d['hi']:+.1f}]"    # noqa: E731
        L.append(f"| {arm} | {_d(c['median_ape'])} | {_d(c['median_signed_all'])} | {_d(c['per_scan_volume_ape'])} | {_d(c['per_plate_kcal_ape'])} | {_d(c['per_plate_kcal_signed'])} | {pp(c['rnri_price'])} | "
                 f"{100 * c['median_ape']['share_improved']:.0f} % / {100 * c['median_ape']['share_worse']:.0f} % |")
    L += ["", "## Contrasts inside each family (arm of the claim minus comparator; negative APE = better); C1 = FROZEN1 - BASE is the pre-registered primary contrast", "",
          "| id | contrast | family | median APE (points) | median signed error (points) | RNRI price (pp) | per-plate kcal APE (points) | per-scan volume APE (points) |", "|---|---|---|---|---|---|---|---|"]
    for cid, (b, a) in FAMILY_CONTRASTS.items():
        for fam, key in (("automatic", "automatic"), ("M", "M")):
            c = S["family_contrasts"][key][cid]
            pp = lambda d: "n/a" if d["point"] != d["point"] else f"{100 * d['point']:+.1f} [{100 * d['lo']:+.1f}, {100 * d['hi']:+.1f}]"    # noqa: E731
            sfx = "" if fam == "automatic" else "-M"
            L.append(f"| {cid} | {b}{sfx} - {a}{sfx} | {fam} | {_d(c['median_ape'])} | {_d(c['median_signed_all'])} | {pp(c['rnri_price'])} | {_d(c['per_plate_kcal_ape'])} | {_d(c['per_scan_volume_ape'])} |")
    dd = S["primary_difference_of_contrasts"]
    L += ["", f"Difference of the two primary contrasts, (FROZEN1-M - BASE-M) - (FROZEN1 - BASE), median APE: {_d(dd)} points ({dd['n']} items, {dd['n_scenes']} scenes).", ""]
    L += ["## Refinement decision and carve gate: automatic order against M (per arm, scenes)", "",
          "| arm | capture | scenes | automatic refine_mode | M refine_mode | decisions that differ (share) | refused -> refined | refined -> refused | carve gate agrees | items with abs change > 2 % | item change median (p10, p90; min, max) % |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        x = S["decisions"][arm]
        ic = x["item_change_pct"]
        fmt = lambda d: ", ".join(f"{k} {v}" for k, v in d.items())                          # noqa: E731
        L.append(f"| {arm} | {x['capture']} | {x['n_scenes']} | {fmt(x['auto_refine_mode'])} | {fmt(x['m_refine_mode'])} | {x['n_flip']} ({100 * x['share_flip']:.0f} %) | {len(x['flip_refused_to_refined'])} | "
                 f"{len(x['flip_refined_to_refused'])} | {x['carve_agree']} / {x['n_scenes']} | {x['n_items_abs_change_gt_2pct']} of {x['n_items_both_found']} | "
                 f"{ic.get('median', float('nan')):+.2f} ({ic.get('p10', float('nan')):+.1f}, {ic.get('p90', float('nan')):+.1f}; {ic.get('min', float('nan')):+.1f}, {ic.get('max', float('nan')):+.1f}) |")
    L += ["", "Scenes whose decision differs (automatic [mode, gain_all, gain_obj] -> M [mode, gain_all, gain_obj]; per-item volume change %):", ""]
    for arm in ARMS:
        for s, d in S["decisions"][arm]["flip_detail"].items():
            L.append(f"* {arm} {s}: {d['auto']} -> {d['m']}; items {d['item_change_pct']}")
    L.append("")
    L += ["Carve gate (estimator chosen per scene; True = space carving, False = plane closing): " + "; ".join(f"{a} automatic {S['decisions'][a]['auto_carve_used']}, M {S['decisions'][a]['m_carve_used']}" for a in ARMS), ""]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------------------------------ reproduction of the committed rows
def repro(new: Path, ref: Path, arms=ARMS) -> dict:
    """The automatic re-run (audited code) against the committed DEV rows: per (arm, scene, item) V_hat, predicted name, found, kcal; per scene the refinement fields are not in the old rows."""
    ni, ns = load(new)
    ri, rs = load(ref)
    out = {}
    for arm in arms:
        a = {(r["scene"], r["gid"]): r for r in ni if r["arm"] == arm}
        b = {(r["scene"], r["gid"]): r for r in ri if r["arm"] == arm}
        keys = sorted(set(a) | set(b))
        dv = [abs(float(a[k]["V_hat"]) - float(b[k]["V_hat"])) for k in keys if k in a and k in b]
        dk = [abs(float(a[k]["pred_kcal"]) - float(b[k]["pred_kcal"])) for k in keys if k in a and k in b]
        out[arm] = {"n_new": len(a), "n_ref": len(b), "keys_equal": set(a) == set(b), "max_abs_dV_ml": max(dv) if dv else None, "max_abs_dkcal": max(dk) if dk else None,
                    "names_differ": sum(1 for k in keys if k in a and k in b and a[k]["pred_name"] != b[k]["pred_name"]), "found_differ": sum(1 for k in keys if k in a and k in b and a[k]["found"] != b[k]["found"]),
                    "scene_status_differ": sum(1 for x in ns if x["arm"] == arm for y in rs if y["arm"] == arm and y["scene"] == x["scene"] and x["status"] != y["status"]),
                    "n_dV_gt_1e-6": sum(1 for d in dv if d > 1e-6)}
    out["identical"] = all(v["keys_equal"] and (v["max_abs_dV_ml"] or 0) <= 1e-6 and v["names_differ"] == 0 and v["found_differ"] == 0 for v in out.values())
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the two real scans
def _runs(root: Path, arm: str) -> dict[str, dict]:
    return {f.stem: json.loads(f.read_text()) for f in sorted((Path(root) / "runs" / arm).rglob("*.json")) if not f.name.endswith(".lift.json") and not f.name.endswith(".tmp.json")}


def real_report(auto_root: Path, m_root: Path, truth_json: Path, ref_json: Path | None = None, arms=("BASE", "FROZEN1")) -> dict:
    """Items paired with data/demo_truth.json by VOLUME RANK (never by name), as frozen_score.real_table; automatic rows next to the M rows; plate / towel ratio of the same item (rank)."""
    truth = json.loads(Path(truth_json).read_text())
    scans = sorted(k for k in truth if k != "note")
    rows, refine = [], {}
    for arm in arms:
        ra, rm = _runs(auto_root, arm), _runs(m_root, arm)
        for scan in scans:
            tr = sorted(truth[scan].items(), key=lambda kv: kv[1]["volume_ml"])
            ja, jm = ra.get(scan), rm.get(scan)
            if ja is None or jm is None:
                continue
            sa = sorted(ja.get("items", []), key=lambda i: float(i.get("volume_pipeline_ml", i.get("volume_ml")) or 0.0))
            sm = sorted(jm.get("items", []), key=lambda i: float(i.get("volume_pipeline_ml", i.get("volume_ml")) or 0.0))
            for k, (tn, t) in enumerate(tr):
                if k >= len(sa) or k >= len(sm):
                    continue
                va = float(sa[k].get("volume_pipeline_ml", sa[k].get("volume_ml")))
                vm = float(sm[k].get("volume_pipeline_ml", sm[k].get("volume_ml")))
                rows.append({"arm": arm, "scan": scan, "true": tn, "name_auto": sa[k].get("name"), "name_m": sm[k].get("name"), "vol_true": t["volume_ml"], "vol_auto": va, "vol_m": vm,
                             "err_auto_pct": 100 * (va / t["volume_ml"] - 1), "err_m_pct": 100 * (vm / t["volume_ml"] - 1), "mass_auto": sa[k].get("mass_g"), "mass_m": sm[k].get("mass_g"), "mass_true": t["mass_g"],
                             "kcal_auto": sa[k].get("kcal"), "kcal_m": sm[k].get("kcal")})
            rf = lambda j: {kk: ((j.get("support") or {}).get("pose_correct") or {}).get("refine", {}).get(kk) for kk in ("mode", "gain_all", "gain_obj", "reason", "mask_note")}    # noqa: E731
            refine[f"{arm}/{scan}"] = {"auto": rf(ja), "m": rf(jm), "carve_auto": ((ja.get("support") or {}).get("carve") or {}).get("used"), "carve_m": ((jm.get("support") or {}).get("carve") or {}).get("used"),
                                      "mask_evidence_auto": (ja.get("support") or {}).get("mask_evidence"), "mask_evidence_m": (jm.get("support") or {}).get("mask_evidence"), "plated_gate_m": (jm.get("plated_gate") or {}).get("plated")}
    ratios = []
    if len(scans) == 2:
        for arm in arms:
            for tn in sorted({r["true"] for r in rows}):
                a = {r["scan"]: r for r in rows if r["arm"] == arm and r["true"] == tn}
                if len(a) == 2:
                    p, t = a[scans[0]], a[scans[1]]
                    ratios.append({"arm": arm, "item": tn, "ratio_auto": p["vol_auto"] / t["vol_auto"], "ratio_m": p["vol_m"] / t["vol_m"]})
    out = {"scans": scans, "rows": rows, "ratios_first_over_second_scan": ratios, "refine": refine}
    if ref_json and Path(ref_json).exists():
        ref = json.loads(Path(ref_json).read_text())["rows"]
        diffs = []
        for r in rows:
            m_ = [x for x in ref if x["arm"] == r["arm"] and x["scan"] == r["scan"] and x["true"] == r["true"]]
            if m_:
                diffs.append(abs(m_[0]["vol"] - r["vol_auto"]))
        out["reproduces_committed_real_table"] = {"n_compared": len(diffs), "max_abs_dvol_ml": max(diffs) if diffs else None}
    return out


def real_md(S: dict, title: str) -> str:
    L = [f"# {title}", "", "Items paired with the weighed truth by volume rank (never by name). N = 4 item measurements (2 scans x kiwi, sweet potato): report only, no interval, no label.", "",
         "| scan | arm | item | name automatic / M | volume mL automatic (err %) | volume mL M (err %) | change % | mass g automatic / M (true) | kcal automatic / M |", "|---|---|---|---|---|---|---|---|---|"]
    for r in S["rows"]:
        f = lambda x: "n/a" if x is None else f"{x:.1f}"                                    # noqa: E731
        L.append(f"| {r['scan'][:15]} | {r['arm']} | {r['true']} | {r['name_auto']} / {r['name_m']} | {r['vol_auto']:.1f} ({r['err_auto_pct']:+.1f}) | {r['vol_m']:.1f} ({r['err_m_pct']:+.1f}) | "
                 f"{100 * (r['vol_m'] / r['vol_auto'] - 1):+.1f} | {f(r['mass_auto'])} / {f(r['mass_m'])} ({r['mass_true']}) | {f(r['kcal_auto'])} / {f(r['kcal_m'])} |")
    L += ["", f"Ratio of the same item, {S['scans'][0][:15]} (plate) / {S['scans'][1][:15]} (towel), volume:", "", "| arm | item | automatic | M |", "|---|---|---|---|"]
    for r in S["ratios_first_over_second_scan"]:
        L.append(f"| {r['arm']} | {r['item']} | {r['ratio_auto']:.3f} | {r['ratio_m']:.3f} |")
    L += ["", "Pose refinement and carve gate per run:", "", "| run | automatic mode / gain_all / gain_obj | M mode / gain_all / gain_obj | carve (automatic, M) | M mask evidence |", "|---|---|---|---|---|"]
    g = lambda d: "n/a" if d is None else f"{d:.3f}"                                       # noqa: E731
    for k, v in S["refine"].items():
        L.append(f"| {k.split('/')[0]} {k.split('/')[1][:15]} | {v['auto']['mode']} / {g(v['auto']['gain_all'])} / {g(v['auto']['gain_obj'])} | {v['m']['mode']} / {g(v['m']['gain_all'])} / {g(v['m']['gain_obj'])} | "
                 f"{v['carve_auto']}, {v['carve_m']} | {v['mask_evidence_m']} |")
    rep = S.get("reproduces_committed_real_table")
    if rep:
        L += ["", f"Reproduction of the committed automatic rows (results/frozen/real/real_table.json): {rep['n_compared']} items compared, max abs volume difference {rep['max_abs_dvol_ml']:.2e} mL."]
    return "\n".join(L) + "\n"


def cell_classes(auto_root: Path, m_root: Path, arms=ARMS) -> dict:
    """For every (arm, scene) cell with an automatic and an M run JSON: the leaves that differ, by class (eval.famm_run.compare_runs): meta, refinement bookkeeping, identity (item ids, names, kinds, mask ids,
    pricing provenance kind, status: what the poses can change only through the lift), downstream numbers.  Counts per arm and the cells with an identity-class difference."""
    from eval import famm_run as FM
    out: dict = {}
    for arm in arms:
        cnt = {"meta": 0, "refinement": 0, "identity": 0, "downstream": 0}
        cells, ident = 0, []
        a1 = {"automatic": {}, "M": {}}                                                    # SEG / FROZEN1: how A1 got the lift labels onto its own cloud ("direct" or nearest neighbour "nn")
        for fa in sorted((Path(auto_root) / "runs" / arm).rglob("*.json")):
            if fa.name.endswith(".lift.json") or fa.name.endswith(".tmp.json"):
                continue
            fm = Path(m_root) / fa.relative_to(auto_root)
            if not fm.exists():
                continue
            ja, jm = json.loads(fa.read_text()), json.loads(fm.read_text())
            d = FM.compare_runs(ja, jm)
            cells += 1
            for key, j in (("automatic", ja), ("M", jm)):
                if "a1" in j:
                    mode = "nn" if (j["a1"] or {}).get("lab0_map") == "nn" else "direct"
                    a1[key][mode] = a1[key].get(mode, 0) + 1
            for k, v in d.items():
                cnt[k] += bool(v)
            if d["identity"]:
                ident.append({"scene": fa.stem, "paths": d["identity"][:8]})
        out[arm] = {"cells": cells, "cells_with_difference_in_class": cnt, "identity_cells": ident, **({"a1_lift_label_transfer": a1} if a1["automatic"] or a1["M"] else {})}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["dev", "repro", "real", "cells"])
    ap.add_argument("--auto", type=Path)
    ap.add_argument("--m", type=Path)
    ap.add_argument("--new", type=Path)
    ap.add_argument("--ref", type=Path)
    ap.add_argument("--truth", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--boot", type=int, default=FS.B_DEFAULT)
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--title", default="Family M (masks-first) against the automatic order")
    a = ap.parse_args(argv)
    if a.cmd == "repro":
        r = repro(a.new, a.ref, tuple(a.arms.split(",")))
        print(json.dumps(r, indent=1))
        if a.out:
            a.out.parent.mkdir(parents=True, exist_ok=True)
            a.out.write_text(json.dumps(r, indent=1))
        return
    a.out.mkdir(parents=True, exist_ok=True)
    if a.cmd == "cells":
        r = cell_classes(a.auto, a.m, tuple(a.arms.split(",")))
        (a.out / "famm_cells.json").write_text(json.dumps(r, indent=1))
        print(json.dumps(r, indent=1))
        return
    if a.cmd == "dev":
        S = dev_report(load(a.auto), load(a.m), a.boot)
        (a.out / "famm_dev.json").write_text(json.dumps(S, indent=1, default=float))
        (a.out / "famm_dev.md").write_text(dev_md(S, a.title))
        print((a.out / "famm_dev.md").read_text())
    else:
        S = real_report(a.auto, a.m, a.truth, a.ref, tuple(a.arms.split(",")) if a.arms != ",".join(ARMS) else ("BASE", "FROZEN1"))
        (a.out / "famm_real.json").write_text(json.dumps(S, indent=1, default=float))
        (a.out / "famm_real.md").write_text(real_md(S, a.title))
        print((a.out / "famm_real.md").read_text())


if __name__ == "__main__":
    main()
