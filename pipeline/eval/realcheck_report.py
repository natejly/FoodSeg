"""realcheck report tables (local, numpy only): markdown tables + one JSON from the realcheck result directories.

    python -m eval.realcheck_report --runs RUNS --gravity gravity.json --posearms DIR --sfm DIR --inventory inventory.json --truth demo_truth.json --out results/realcheck/tables
    optional: --naming naming.json --heat heat.json

Every table row states N (runs, scans, items, frames).  No confidence intervals are formed from 2 scans / 4 items: ranges and SDs over frame-grid phases only; the weighed truth is
mass (g); the volume truth is mass / handbook density (not measured).
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from eval.realcheck_agg import load


def f1(x, d=1):
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{d}f}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--gravity", type=Path)
    ap.add_argument("--posearms", type=Path)
    ap.add_argument("--sfm", type=Path)
    ap.add_argument("--inventory", type=Path)
    ap.add_argument("--truth", type=Path, required=True)
    ap.add_argument("--naming", type=Path)
    ap.add_argument("--heat", type=Path)
    ap.add_argument("--naming-summary", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    truth = json.loads(a.truth.read_text())
    rows = [r for r in load(a.runs) if "error" not in r and r["tag"] != "smoke2" and r["tag"] != "smoke"]
    L: list[str] = []
    J: dict = {}
    sc_id = lambda s: s[9:15]            # noqa: E731
    nkey = lambda n: 10 ** 6 if n == "all" else int(n)   # noqa: E731

    # ---- T1 inventory
    if a.inventory:
        inv = json.loads(a.inventory.read_text())
        L += ["### T1. Inventory and trajectory statistics (N = 3 scans with poses; 2 with images)", "",
              "| scan | frames | rgb / depth files | dist to look-at m (min/med/max) | elevation deg (min/med/max) | azimuth arc deg | largest az gap deg | median step deg | linear speed m/s (med/p100) | duration s |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in inv:
            L.append(f"| {r['scan'][:15]} | {r['frames']} | {r['n_rgb']} / {r['n_depth']} | {r['dist_m'][0]:.3f} / {r['dist_m'][2]:.3f} / {r['dist_m'][4]:.3f} | {r['elev_deg'][0]:.0f} / {r['elev_deg'][2]:.0f} / {r['elev_deg'][4]:.0f} | {r['arc_deg']:.0f} | {r['largest_azimuth_gap_deg']:.0f} | {r['step_deg_median']:.2f} | {r['linear_speed_mps'][2]:.2f} / {r['linear_speed_mps'][4]:.2f} | {r['duration_s']:.0f} |")
        L.append("")

    # ---- group
    g = defaultdict(list)
    for r in rows:
        g[(r["tag"], r["scan"], r["name"], str(r["n"]))].append(r)
    def stat(rs, k):
        x = np.array([r[k] for r in rs], float)
        return x.mean(), (x.std(ddof=1) if len(x) > 1 else 0.0), x.min(), x.max()

    # ---- T2 weighed items, all frames, base
    L += ["### T2. Weighed items, adopted pipeline, all frames (N = 1 run per scan x item; 4 scan-item pairs; truth volume = mass / handbook density, truth mass weighed)", "",
          "| scan | item | frames | volume raw mL | err % | volume corrected mL | err % | mass raw g | err % | mass corrected g | err % | truth mL / g |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    T2 = {}
    for (tag, sc, nm, n), rs in sorted(g.items()):
        if tag != "base" or n != "all":
            continue
        t = truth[sc][nm]
        r = rs[0]
        e = lambda v, tr: 100 * (v - tr) / tr   # noqa: E731
        T2[f"{sc}|{nm}"] = dict(raw=r["raw"], corr=r["corr"], mass_raw=r["mass_raw"], mass_corr=r["mass_corr"], frames=r["n_frames"])
        L.append(f"| {sc_id(sc)} | {nm} | {r['n_frames']} | {r['raw']:.1f} | {e(r['raw'], t['volume_ml']):+.1f} | {r['corr']:.1f} | {e(r['corr'], t['volume_ml']):+.1f} | {r['mass_raw']:.1f} | {e(r['mass_raw'], t['mass_g']):+.1f} | {r['mass_corr']:.1f} | {e(r['mass_corr'], t['mass_g']):+.1f} | {t['volume_ml']} / {t['mass_g']} |")
    ape = [abs(100 * (v["raw"] - truth[k.split('|')[0]][k.split('|')[1]]["volume_ml"]) / truth[k.split('|')[0]][k.split('|')[1]]["volume_ml"]) for k, v in T2.items()]
    apec = [abs(100 * (v["corr"] - truth[k.split('|')[0]][k.split('|')[1]]["volume_ml"]) / truth[k.split('|')[0]][k.split('|')[1]]["volume_ml"]) for k, v in T2.items()]
    L += ["", f"Median absolute volume error over these N = {len(ape)} scan-item pairs: raw {np.median(ape):.1f} %, corrected {np.median(apec):.1f} % (mean {np.mean(ape):.1f} / {np.mean(apec):.1f} %).", ""]
    J["T2"] = T2

    # ---- T3 precision vs frame count (base)
    L += ["### T3. Frame count: spread over evenly spaced subsets (base; per scan x item, N = 4 grid phases per n, N = 1 for all frames)", "",
          "| scan | item | n frames | N runs | raw mean mL | raw SD mL | raw CV % | range mL | dev of mean from full-frame run % | corrected mean mL | corrected SD mL |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    cv_by_n = defaultdict(list)
    dev_by_n = defaultdict(list)
    for (tag, sc, nm, n), rs in sorted(g.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2], nkey(kv[0][3]))):
        if tag != "base":
            continue
        m, s, lo, hi = stat(rs, "raw")
        mc, sc_, _, _ = stat(rs, "corr")
        full = g[("base", sc, nm, "all")][0]["raw"]
        dev = 100 * (m - full) / full
        cv = 100 * s / m
        if n != "all":
            cv_by_n[n].append(cv)
            dev_by_n[n].append(abs(dev))
        L.append(f"| {sc_id(sc)} | {nm} | {n} | {len(rs)} | {m:.1f} | {s:.1f} | {cv:.1f} | {lo:.1f} - {hi:.1f} | {dev:+.1f} | {mc:.1f} | {sc_:.1f} |")
    L += ["", "Pooled over the 4 scan-item pairs (N = 4 CVs per n; each CV from N = 4 phases):", "", "| n frames | median CV % | max CV % | median abs deviation of the subset mean from the full-frame run % |", "|---|---|---|---|"]
    for n in sorted(cv_by_n, key=nkey):
        L.append(f"| {n} | {np.median(cv_by_n[n]):.1f} | {max(cv_by_n[n]):.1f} | {np.median(dev_by_n[n]):.1f} |")
    L.append("")
    J["T3"] = {n: dict(cv=cv_by_n[n], dev=dev_by_n[n]) for n in cv_by_n}

    # ---- T4 repeat scans
    L += ["### T4. Repeat scans of the same items (plate scan 212836 vs paper-towel scan 213105; N = 2 scans, label-free precision between scans; scans differ in support, camera height and orbit)", "",
          "| item | n frames | volume scan 212836 mL | volume scan 213105 mL | difference % of mean | corrected: difference % |", "|---|---|---|---|---|---|"]
    rep = {}
    for nm in ("kiwi", "sweet potato"):
        for n in ("12", "24", "48", "96", "all"):
            a_ = g[("base", "20261017_212836_scan", nm, n)]
            b_ = g[("base", "20261017_213105_scan", nm, n)]
            va, vb = np.mean([r["raw"] for r in a_]), np.mean([r["raw"] for r in b_])
            ca, cb = np.mean([r["corr"] for r in a_]), np.mean([r["corr"] for r in b_])
            d = 100 * (va - vb) / ((va + vb) / 2)
            rep[f"{nm}|{n}"] = d
            L.append(f"| {nm} | {n} | {va:.1f} | {vb:.1f} | {d:+.1f} | {100 * (ca - cb) / ((ca + cb) / 2):+.1f} |")
    L.append("")
    J["T4"] = rep

    # ---- T5 variants
    L += ["### T5. Ablations and arms on the weighed items (N = 2 runs at n = 48 phases 0-1; N = 1 run at all frames; delta vs base at the same frames, same phases)", "",
          "| tag | scan | item | frames | N | raw mean mL | delta vs base mL | delta vs base % | err vs truth % |", "|---|---|---|---|---|---|---|---|---|"]
    for (tag, sc, nm, n), rs in sorted(g.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2], nkey(kv[0][3]))):
        if tag == "base" or n not in ("48", "all"):
            continue
        # matched base runs: same phases
        ph = {r["phase"] for r in rs}
        b = [r for r in g[("base", sc, nm, n)] if r["phase"] in ph]
        m = np.mean([r["raw"] for r in rs]); mb = np.mean([r["raw"] for r in b])
        L.append(f"| {tag} | {sc_id(sc)} | {nm} | {n} | {len(rs)} | {m:.1f} | {m - mb:+.1f} | {100 * (m - mb) / mb:+.1f} | {100 * (m - truth[sc][nm]['volume_ml']) / truth[sc][nm]['volume_ml']:+.1f} |")
    L.append("")

    # ---- T6 gravity
    if a.gravity:
        gr = json.loads(a.gravity.read_text())
        L += ["### T6. Up direction and table (N = 2 scans, 292 and 207 frames; per-frame fits on every frame)", "",
              "| scan | poses | fused table normal vs +Y deg | gate fires (2 deg) | per-frame table normal vs +Y deg: median / p90 | trend deg per 100 frames | table height at item centre across frames: SD / range mm | g1 ring up vs +Y deg | g2 rim up vs +Y deg |", "|---|---|---|---|---|---|---|---|---|"]
        for s in gr:
            for tag, v in s["sets"].items():
                pf, ue = v["per_frame"], v["up_estimates_deg_from_Y"]
                L.append(f"| {s['scan'][9:15]} (N frames {pf['n']}) | {tag} | {v['fit_tilt_deg']:.2f} | {v['gate_fallback_fires']} | {pf['tilt_median_deg']:.2f} / {pf['tilt_p90_deg']:.2f} | {pf['tilt_trend_deg_per_100_frames']:+.2f} | {pf['z_sd_mm']:.2f} / {pf['z_range_mm']:.1f} | {f1(ue['g1_table_ring'], 2)} | {f1(ue['g2_dish_rim'], 2)} |")
        L += ["", "Support height under each item at its centre, mm above the fused ungated table plane (N = 1 item centre each):", "",
              "| scan | poses | item | gravity-horizontal plane | gate-selected plane | local ring (const) | ring status | rim-normal tilt shift across the item radius | fit-vs-gravity shift across the radius |", "|---|---|---|---|---|---|---|---|---|"]
        for s in gr:
            for tag, v in s["sets"].items():
                for nm, it in v["items"].items():
                    L.append(f"| {s['scan'][9:15]} | {tag} | {nm} | {it['gravity_plane_mm']:+.2f} | {it['used_plane_mm']:+.2f} | {f1(it['ring_const_mm_above_fit'], 1)} | {it['ring_status']} | {f1(it['rim_shift_across_radius_mm'], 2)} | {it['fit_vs_gravity_shift_across_radius_mm']:.2f} |")
        L.append("")
        J["gravity"] = gr

    # ---- T7 pose arms
    if a.posearms:
        L += ["### T7. Pose / depth arms on the real scans (N = 1 frame subset of 48 per scan, phase 0; label-free consistency of 24 of them; volume = run_meal with those poses, raw mL)", "",
              "| scan | arm | ICP translation correction median mm | ICP rotation median deg | table-normal RMS deg | table-height SD mm | kiwi mL | sweet potato mL | kiwi delta vs R0 % | sweet potato delta vs R0 % |", "|---|---|---|---|---|---|---|---|---|---|"]
        for f in sorted(a.posearms.glob("*.json")):
            d = json.loads(f.read_text())
            r0 = {i["name"]: i["volume_pipeline_ml"] or i["volume_ml"] for i in d["arms"]["R0"]["items"]}
            for k, v in d["arms"].items():
                if "error" in v:
                    L.append(f"| {d['scan'][9:15]} | {k} | error | | | | | | | |")
                    continue
                c, pl = v["consist"]["summary"], v["consist"]["plane"]
                vol = {i["name"]: (i["volume_pipeline_ml"] or i["volume_ml"]) for i in v["items"]}
                L.append(f"| {d['scan'][9:15]} | {k} | {c['icp_t_mm_median']:.2f} | {c['icp_r_deg_median']:.3f} | {pl['normal_rms_deg']:.2f} | {pl['height_std_mm']:.2f} | {vol['kiwi']:.1f} | {vol['sweet potato']:.1f} | {100 * (vol['kiwi'] - r0['kiwi']) / r0['kiwi']:+.1f} | {100 * (vol['sweet potato'] - r0['sweet potato']) / r0['sweet potato']:+.1f} |")
        L.append("")
    if a.sfm:
        L += ["### T8. COLMAP SfM on real food frames (N = 48 frames per scan, 1 subset per scan; CPU SIFT, exhaustive matching)", "",
              "| scan / phase | arm | registered | pairs verified / possible | mean reprojection px | variant | centre residual to ARKit mm: median / p90 | rotation diff to ARKit deg: median / p90 | kiwi mL | sweet potato mL | gravity gate fired |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for f in sorted(a.sfm.glob("*.json")):
            d = json.loads(f.read_text())
            if "error" in d and not d.get("variants"):
                L.append(f"| {d['scan'][9:15]} | error {d['error'][:60]} | | | | | | | | | |")
                continue
            db, mod = d["colmap"]["db"], d["colmap"]["models"]
            for k, v in d["variants"].items():
                arm = k.split("_")[0]
                it = {i["name"]: i["volume_pipeline_ml"] for i in v.get("items", [])}
                pl = v.get("plane") or {}
                L.append(f"| {d['scan'][9:15]} / p{d['phase']} | {arm} | {mod[arm].get('n_registered')} | {db['pairs_verified']} / {db['pairs_possible']} | {f1(mod[arm].get('mean_reproj_px'), 2) if (mod[arm].get('mean_reproj_px') or 0) < 100 else 'degenerate'} | {k.split('_', 1)[1]} | {v['vs_arkit']['centre_mm']['median']:.1f} / {v['vs_arkit']['centre_mm']['p90']:.1f} | {v['vs_arkit']['rot_deg']['median']:.2f} / {v['vs_arkit']['rot_deg']['p90']:.2f} | {f1(it.get('kiwi'))} | {f1(it.get('sweet potato'))} | {pl.get('gravity_fallback', 'not logged')} |")
        L.append("")
    if a.heat and a.heat.exists():
        L += ["### T9. Name prompts on the real frames (48 evenly spaced frames per scan, N = 2 scans x 2 items; coverage = share of the item's pixels inside the union of the prompt's detections with score >= t, mean over frames)", "",
              "| scan | t | item | covered by 'kiwi' | covered by 'sweet potato' | covered by 'potato' | covered by 'kiwi fruit' | frames 'kiwi' / 'sweet potato' / 'potato' prompt fired (of 48) | argmax name | optimal assignment |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in json.loads(a.heat.read_text()):
            for t, v in r["per_thresh"].items():
                for it, c in v["coverage_item_by_prompt"].items():
                    fi = v["frames_prompt_fired"]
                    L.append(f"| {r['scan'][9:15]} | {t} | {it} | {c['kiwi']:.2f} | {c['sweet potato']:.2f} | {c['potato']:.2f} | {c['kiwi fruit']:.2f} | {fi['kiwi']} / {fi['sweet potato']} / {fi['potato']} | {v['argmax_name'][it]} | {v['hungarian'][it]} |")
        L.append("")
    if a.naming_summary and a.naming_summary.exists():
        ns = json.loads(a.naming_summary.read_text())
        L += ["### T10. VLM naming of the two real foods (Qwen3-VL-8B, temperature 0; items scored = kiwi and sweet potato in each of 2 scans, N = 4 unless stated)", "",
              "| arm | what | N scored | right (strict exact) | accuracy % |", "|---|---|---|---|---|"]
        desc = {"N0": "adopted scan-level namer, 2 full frames, list of names (item right if its name is in the list); 2 runs", "RM": "run_meal path: crops of the 3D footprint, 3 frames, majority vote, 6 frame-set repeats x 2 scans = 12 runs"}
        for k, v in ns["scan_level"].items():
            L.append(f"| {k} | {desc[k]} | {v['items_scored']} | {v['right']} | {v['accuracy_pct']:.0f} |")
        for k, v in ns["instance"].items():
            if k.split(":")[1] in ("O-dim-j", "O-dim-sc", "C-dim-a30", "C-dim-a10", "C-dim-b", "O-plain-j", "C-plain-a30"):
                L.append(f"| {k} | per-instance crops, 4 views, 896 px | {v['N']} | {v['right']} | {v['accuracy_pct']:.0f} |")
        L.append("")
    for name, path in (("naming", a.naming), ("heat", a.heat)):
        if path and path.exists():
            J[name] = json.loads(path.read_text())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    cols = ["tag", "scan", "n", "phase", "n_frames", "name", "raw", "corr", "env", "mass_raw", "mass_corr", "height_mm", "footprint_cm2", "dish_dz_mm", "kcal_corr", "density", "kind", "refine_mode", "tilt_deg", "fallback", "dish_mode", "dish_status", "seconds"]
    (a.out.parent / (a.out.name + "_runs.csv")).write_text(",".join(cols) + "\n" + "\n".join(",".join("" if r.get(c) is None else str(r.get(c)) for c in cols) for r in rows) + "\n")
    a.out.with_suffix(".md").write_text("\n".join(L) + "\n")
    a.out.with_suffix(".json").write_text(json.dumps(J, indent=1, default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main()
