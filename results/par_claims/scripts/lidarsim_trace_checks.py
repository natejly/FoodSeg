#!/usr/bin/env python3
"""Audit of docs/LIDAR_SIM_V3.md: number-by-number trace of the document's tables and sentences to the committed result files.

For every check the DOC value is parsed out of docs/LIDAR_SIM_V3.md itself (by line number and a regular expression, so no number is
re-typed), the FILE value is read from results/lidarsim/** (or the other committed file named in the check), and the two are compared
at the document's own rounding (a doc string with d decimals matches when |doc - file| <= 0.5 * 10^-d).  A mismatch is printed with
both values; whether it is a rounding / truncation habit or a real error is decided by hand in the audit.

    python3 -I results/par_claims/scripts/lidarsim_trace_checks.py [--json OUT.json]

Prints one line per mismatch, a summary count and the plate-only values that already sit inside the committed summaries (paired 'plate' /
'bowl' splits, error maps by plate scene, persistence by plate scene); exit code 0.  Reads only; one process; nice 10.  Each check carries
the document line it came from as its id ('L132', ...); the first argument of check() is a working label and is overwritten in main().
Audit result at commit 0ea45f16: 1036 checks, 14 flagged (rounding or truncation of the printed number, the real-column frame count, the
3 thin items, the mislabelled 'v3 plate' row of section 10); all are discussed in results/par_claims/lidarsim.json.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

try:
    os.nice(10)
except OSError:
    pass

ROOT = Path(__file__).resolve().parents[3]
R = ROOT / "results" / "lidarsim"
DOC = (ROOT / "docs" / "LIDAR_SIM_V3.md").read_text().split("\n")

NUM = r"[-+]?\d+(?:\.\d+)?"
RESULTS: list[dict] = []


def L(n: int) -> str:
    return DOC[n - 1]


def J(rel: str):
    return json.load(open(R / rel))


def dec(s: str) -> int:
    return len(s.split(".")[1]) if "." in s else 0


def check(cid: str, line: int, label: str, doc_s: str, file_v: float, src: str, tol_extra: float = 0.0):
    d = dec(doc_s)
    dv = float(doc_s)
    ok = abs(dv - file_v) <= 0.5 * 10 ** (-d) + 1e-9 + tol_extra
    RESULTS.append({"id": cid, "line": line, "label": label, "doc": doc_s, "file": file_v, "ok": ok, "src": src})
    return ok


def find(line: int, pattern: str, flags: int = 0):
    m = re.search(pattern, L(line), flags)
    if not m:
        RESULTS.append({"id": "PARSE", "line": line, "label": pattern, "doc": None, "file": None, "ok": False, "src": "doc parse failed"})
        return None
    return m


def nums_after(line: int, anchor: str, n: int):
    """the n numbers (as strings) that follow the first occurrence of `anchor` on a doc line."""
    s = L(line)
    i = s.find(anchor)
    if i < 0:
        RESULTS.append({"id": "PARSE", "line": line, "label": anchor, "doc": None, "file": None, "ok": False, "src": "anchor not found"})
        return [None] * n
    out = re.findall(NUM, s[i + len(anchor):])
    return out[:n]


def triples(line: int, start: str = "", end: str = ""):
    s = L(line)
    if start:
        s = s[s.find(start):]
    if end and end in s:
        s = s[: s.find(end)]
    return re.findall(r"(" + NUM + r") \[(" + NUM + r"), (" + NUM + r")\]", s)


def check_triple(cid, line, label, tri, file3, src):
    ok = True
    for k, (s, f) in enumerate(zip(tri, file3)):
        ok &= check(cid, line, f"{label} [{'pt lo hi'.split()[k]}]", s, f, src)
    return ok


def csv_rows(rel):
    return list(csv.DictReader(open(R / rel)))


# ---------------------------------------------------------------------------------------------------------------- Section 1: ARKit
def arkit():
    A = J("arkit/lidarsim_arkit_stats.json")
    rows = {(float(r["lo"]), float(r["hi"]) if r["hi"] else None): r for r in csv_rows("arkit/err_by_range.csv")}
    # line 33: MAD-sigma (median bias) by range
    s = L(33)
    pairs = re.findall(r"(" + NUM + r") \((" + NUM + r")\)", s)
    bins = [(0.3, 0.5), (0.5, 0.75), (0.75, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 3.0)]
    for (mad, med), b in zip(pairs, bins):
        r = rows[b]
        check("C04", 33, f"MAD-sigma range {b}", mad, 1000 * float(r["rstd_mad"]), "arkit/err_by_range.csv rstd_mad")
        check("C04", 33, f"median bias range {b}", med, 1000 * float(r["median"]), "arkit/err_by_range.csv median")
    # line 34: incidence
    inc = {r["lo"]: r for r in A["a_error"]["by_incidence_deg_far_0p3_5m"]}
    for v, lo in zip(nums_after(34, "0-15 / 30-45 / 60-70 / 70-80 deg |", 4), (0.0, 30.0, 60.0, 70.0)):
        check("C04", 34, f"MAD-sigma incidence from {lo}", v, 1000 * inc[lo]["rstd_mad"], "arkit JSON a_error.by_incidence_deg_far_0p3_5m")
    # line 35: edge distance
    ed = {r["lo"]: r for r in A["a_error"]["by_edge_distance_px"]}
    for v, lo in zip(nums_after(35, "0-0.5 / 1.5-2.5 / 4.5-7.5 / > 7.5 px |", 4), (0.0, 1.5, 4.5, 7.5)):
        check("C04", 35, f"MAD-sigma edge distance from {lo}", v, 1000 * ed[lo]["rstd_mad"], "arkit JSON a_error.by_edge_distance_px")
    # line 36: edge profile
    m = find(36, r"(\d\.\d+) px \(ideal box-downsampled reference (\d\.\d+) px\); fg bleed (\d\.\d+) px, bg bleed (\d\.\d+) px")
    if m:
        lo = A["b_edge_profile"]["all"]["lowres"]
        idl = A["b_edge_profile"]["all"]["ideal_box_reference"]
        check("C05", 36, "edge width median profile", m.group(1), lo["width_10_90_px_median_profile"], "arkit JSON b_edge_profile.all.lowres")
        check("C05", 36, "ideal-box edge width", m.group(2), idl["width_10_90_px_median_profile"], "arkit JSON b_edge_profile.all.ideal_box_reference")
        check("C05", 36, "fg bleed", m.group(3), lo["fg_bleed_px"], "arkit JSON ...lowres.fg_bleed_px")
        check("C05", 36, "bg bleed", m.group(4), lo["bg_bleed_px"], "arkit JSON ...lowres.bg_bleed_px")
    # line 37: RGB-edge following
    m = find(37, r"slope (\d\.\d+), r (\d\.\d+) \(ideal box reference: (\d\.\d+), (\d\.\d+)\)")
    if m:
        f = A["b_edge_profile"]["rgb_edge_following"]
        check("C05", 37, "RGB slope (rigid offset removed)", m.group(1), f["corr_low_vs_rgb_rigid_offset_removed"]["slope"], "arkit JSON b_edge_profile.rgb_edge_following")
        check("C05", 37, "RGB r", m.group(2), f["corr_low_vs_rgb_rigid_offset_removed"]["r"], "same")
        check("C05", 37, "ideal-box slope", m.group(3), f["corr_idealbox_vs_rgb_rigid_offset_removed"]["slope"], "same")
        check("C05", 37, "ideal-box r", m.group(4), f["corr_idealbox_vs_rgb_rigid_offset_removed"]["r"], "same")
    # line 38: band-pass survival
    bp = {r["sigma_px"]: r for r in A["c_bandpass_survival"]["rows"]}
    v = nums_after(38, "DoG sigma 0.75 / 1.5 / 3 px, bumps < 2 mm) |", 3)
    for s_, sg in zip(v, (0.75, 1.5, 3.0)):
        check("C05", 38, f"band-pass survival sigma {sg} (<2 mm)", s_, bp[sg]["0-2mm"]["slope_low_on_ref"], "arkit JSON c_bandpass_survival")
    v = nums_after(38, "for 5-10 mm bumps", 3)
    for s_, sg in zip(v, (0.75, 1.5, 3.0)):
        check("C05", 38, f"band-pass survival sigma {sg} (5-10 mm)", s_, bp[sg]["5-10mm"]["slope_low_on_ref"], "arkit JSON c_bandpass_survival")
    # line 39: confidence shares
    v = nums_after(39, "confidence level shares 0 / 1 / 2 |", 3)
    lv = A["d_confidence"]["levels"]
    for s_, k in zip(v, "012"):
        check("C05", 39, f"confidence share level {k} (%)", s_, 100 * lv[k]["frac"], "arkit JSON d_confidence.levels")
    # line 40: Spearman
    v = nums_after(40, "edge distance |", 2)
    sp = A["d_confidence"]["spearman_with_conf"]
    check("C05", 40, "Spearman(conf, abs error)", v[0], sp["abs_err"]["all_px"], "arkit JSON d_confidence.spearman_with_conf")
    check("C05", 40, "Spearman(conf, edge distance)", v[1], sp["edge_dist_px"]["all_px"], "same")
    # line 27: 16 mm nearer
    check("C03", 27, "median bias all px (mm), doc '16 mm'", "16", -1000 * A["a_error"]["overall_all_px"]["median"], "arkit JSON a_error.overall_all_px.median", tol_extra=0.5)
    # line 42: temporal + intrinsics
    F = J("arkit_full/lidarsim_arkit_stats.json")
    pooled = {r["lag"]: r for r in F["e_temporal"]["pooled_over_scenes"]}
    lags = [1, 2, 3, 5, 8]
    s = L(42)
    g1 = re.search(r"is (" + NUM + r") / (" + NUM + r") / (" + NUM + r") / (" + NUM + r") / (" + NUM + r") \(frame-mean removed", s)
    g2 = re.search(r"frame-mean removed (" + NUM + r") / (" + NUM + r") / (" + NUM + r") / (" + NUM + r") / (" + NUM + r");", s)
    g3 = re.search(r"same-pixel unwarped (" + NUM + r") / (" + NUM + r") / (" + NUM + r") / (" + NUM + r") / (" + NUM + r")\)", s)
    for g, key, lab in ((g1, "r_warp_raw", "pose-warped raw"), (g2, "r_warp_demeaned", "frame-mean removed"), (g3, "r_samepix_raw", "same-pixel unwarped")):
        if not g:
            RESULTS.append({"id": "PARSE", "line": 42, "label": lab, "doc": None, "file": None, "ok": False, "src": "parse"})
            continue
        for k, lag in enumerate(lags):
            check("C06", 42, f"temporal {lab} lag {lag} ({pooled[lag]['dt_median_s']:.2f} s)", g.group(k + 1), pooled[lag][key], "arkit_full JSON e_temporal.pooled_over_scenes")
    check("C06", 42, "far-from-edge MAD with real intrinsics (mm)", "13.6", 1000 * F["a_error"]["overall_far_from_edges_px"]["rstd_mad"], "arkit_full JSON a_error.overall_far_from_edges_px.rstd_mad")


# ---------------------------------------------------------------------------------------------------------------- label-free (Section 1, 4a)
def lf_mean(summary, group, key):
    return summary[group]["stats"][key]["mean"]


def labelfree():
    S = J("labelfree/summary.json")
    s = L(45)
    m = re.search(r"conf-2 share real (" + NUM + r") vs sim iphone_v2 recipe v1 / v2 (" + NUM + r") / (" + NUM + r");", s)
    if m:
        for k, g in enumerate(("real_ipad", "sim_iphone_v2_recipe_v1", "sim_iphone_v2_recipe_v2")):
            check("C07", 45, f"conf-2 share {g}", m.group(k + 1), lf_mean(S, g, "conf2_frac"), "labelfree/summary.json")
    m = re.search(r"flat 9x9-patch RMS (" + NUM + r") mm real vs (" + NUM + r") / (" + NUM + r");", s)
    if m:
        for k, g in enumerate(("real_ipad", "sim_iphone_v2_recipe_v1", "sim_iphone_v2_recipe_v2")):
            check("C07", 45, f"flat patch RMS {g}", m.group(k + 1), lf_mean(S, g, "patch_rms_med_mm"), "labelfree/summary.json")
    m = re.search(r"power at 0.3 cycles/px (" + NUM + r") vs (" + NUM + r") / (" + NUM + r") mm", s)
    if m:
        for k, g in enumerate(("real_ipad", "sim_iphone_v2_recipe_v1", "sim_iphone_v2_recipe_v2")):
            check("C07", 45, f"PSD at 0.3 {g}", m.group(k + 1), lf_mean(S, g, "psd_level_0p3_mm2"), "labelfree/summary.json")
    m = re.search(r"PSD slope 0.2-0.5 cycles/px (" + NUM + r") vs (" + NUM + r") / (" + NUM + r");", s)
    if m:
        for k, g in enumerate(("real_ipad", "sim_iphone_v2_recipe_v1", "sim_iphone_v2_recipe_v2")):
            check("C07", 45, f"PSD slope {g}", m.group(k + 1), lf_mean(S, g, "psd_slope_high"), "labelfree/summary.json")
    m = re.search(r"in (" + NUM + r") % of cases \(sim (" + NUM + r") / (" + NUM + r") %\)", s)
    if m:
        for k, g in enumerate(("real_ipad", "sim_iphone_v2_recipe_v1", "sim_iphone_v2_recipe_v2")):
            check("C07", 45, f"low-conf clustered % {g}", m.group(k + 1), 100 * lf_mean(S, g, "lowconf_clustered_frac"), "labelfree/summary.json")
    m = re.search(r"blobs > 3 mm per 10k px (" + NUM + r") vs (" + NUM + r") / (" + NUM + r")\.", s)
    if m:
        for k, g in enumerate(("real_ipad", "sim_iphone_v2_recipe_v1", "sim_iphone_v2_recipe_v2")):
            check("C07", 45, f"blobs >3mm 1px {g}", m.group(k + 1), lf_mean(S, g, "blob_t3_a1-1_per10k"), "labelfree/summary.json")
    m = re.search(r"(\d+) scans / (\d+) frames vs (\d+) sim scans / (\d+) frames", L(45))
    if m:
        RESULTS.append({"id": "C07", "line": 45, "label": "scan/frame counts", "doc": m.group(0),
                        "file": "real %s/%s, sim %s/%s" % (S["real_ipad"]["n_scans"], S["real_ipad"]["n_frames_total"],
                                                          S["sim_iphone_v2_recipe_v1"]["n_scans"] + S["sim_iphone_v2_recipe_v2"]["n_scans"],
                                                          S["sim_iphone_v2_recipe_v1"]["n_frames_total"] + S["sim_iphone_v2_recipe_v2"]["n_frames_total"]),
                        "ok": (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))) == (
                            S["real_ipad"]["n_scans"], S["real_ipad"]["n_frames_total"],
                            S["sim_iphone_v2_recipe_v1"]["n_scans"] + S["sim_iphone_v2_recipe_v2"]["n_scans"],
                            S["sim_iphone_v2_recipe_v1"]["n_frames_total"] + S["sim_iphone_v2_recipe_v2"]["n_frames_total"]),
                        "src": "labelfree/summary.json"})


def table_cells(line: int):
    return [c.strip() for c in L(line).strip().strip("|").split("|")]


def plate_table():
    """Section 4a table (lines 91-101) against labelfree_plate/summary.json (mean over scans)."""
    S = J("labelfree_plate/summary.json")
    cols = ["real", "sim_lidar", "sim_v3", "sim_v3p", "sim_v3a"]          # doc columns: real | iphone_v2 | v3 default | v3p | v3a
    rows = {
        91: ("conf2_frac", None), 92: ("lowconf_clustered_frac", None), 93: ("lowconf_abs_res_mm", None), 94: ("patch_rms_med_mm", None), 95: ("acc_sigma_hp_mm", None),
        96: ("psd_slope_high", None), 97: ("psd_level_0p3_mm2", None), 98: ("edge_width_med_px", "edge_frac_le_1p5"), 99: ("edge_rgb_rank_mean", None), 100: ("corr_gd_gi", None),
        101: ("tmp_c2_b3-6cm_sigma_mm", None),
    }
    for line, (k1, k2) in rows.items():
        cells = table_cells(line)
        for ci, g in enumerate(cols):
            vals = re.findall(NUM, cells[1 + ci])
            check("C10", line, f"4a {k1} {g}", vals[0], S[g]["stats"][k1]["mean"], "labelfree_plate/summary.json")
            if k2:
                check("C10", line, f"4a {k2} {g}", vals[1], S[g]["stats"][k2]["mean"], "labelfree_plate/summary.json")
    # ablation sentence line 103: patch RMS 0.643 / 0.633 and ratios 4x / 25x / 15x
    m = re.search(r"same patch RMS (" + NUM + r") / (" + NUM + r")", L(103))
    if m:
        check("C11", 103, "noleak patch RMS", m.group(1), S["sim_v3p_noleak"]["stats"]["patch_rms_med_mm"]["mean"], "labelfree_plate/summary.json")
        check("C11", 103, "noanchornoise patch RMS", m.group(2), S["sim_v3p_noanchornoise"]["stats"]["patch_rms_med_mm"]["mean"], "labelfree_plate/summary.json")
    r_ = S["sim_v3p"]["stats"]["patch_rms_med_mm"]["mean"] / S["real"]["stats"]["patch_rms_med_mm"]["mean"]
    RESULTS.append({"id": "C10", "line": 103, "label": "patch RMS ratio v3p / real (doc '4x')", "doc": "4", "file": r_, "ok": abs(r_ - 4) < 0.5, "src": "labelfree_plate/summary.json"})
    r_ = S["sim_v3p"]["stats"]["psd_level_0p3_mm2"]["mean"] / S["real"]["stats"]["psd_level_0p3_mm2"]["mean"]
    RESULTS.append({"id": "C10", "line": 103, "label": "PSD 0.3 ratio v3p / real (doc '25x')", "doc": "25", "file": r_, "ok": abs(r_ - 25) < 1.0, "src": "labelfree_plate/summary.json"})
    r_ = S["sim_lidar"]["stats"]["psd_level_0p3_mm2"]["mean"] / S["real"]["stats"]["psd_level_0p3_mm2"]["mean"]
    RESULTS.append({"id": "C10", "line": 103, "label": "PSD 0.3 ratio iphone_v2 / real (doc '15x')", "doc": "15", "file": r_, "ok": abs(r_ - 15) < 1.0, "src": "labelfree_plate/summary.json"})


def section3():
    """Section 3 table (lines 73-81) against fit/arkit_compare.json."""
    C = J("fit/arkit_compare.json")
    cols = ["real", "iphone_v2", "v3_default", "v3_plate", "v3_arkit_room"]
    spec = {
        73: [("conf0", 100), ("conf1", 100)], 74: [("mad_far_mm", 1), ("mad_near_mm", 1)], 75: [("edge_w_px", 1)], 76: [("fg_bleed_px", 1), ("bg_bleed_px", 1)],
        77: [("rgb_slope", 1), ("rgb_r", 1)], 78: [("bp0.75_0-2mm", 1), ("bp0.75_5-10mm", 1)], 79: [("bp3.0_0-2mm", 1), ("bp3.0_5-10mm", 1)],
        80: [("res0.75_mm", 1), ("res3.0_mm", 1)], 81: [("conf_vs_abserr", 1), ("conf_vs_edgedist", 1)],
    }
    for line, items in spec.items():
        cells = table_cells(line)
        for ci, g in enumerate(cols):
            vals = re.findall(NUM, cells[1 + ci])
            for (k, mult), v in zip(items, vals):
                f = C[g][k]
                if f != f:      # NaN (v3 default has no edge crossing)
                    continue
                check("C08", line, f"3 {k} {g}", v, mult * f, "fit/arkit_compare.json")
    # n_frames of the real column vs simulated columns
    RESULTS.append({"id": "C08", "line": 69, "label": "frames behind the real column (doc: 'same frames', 120 of 294)", "doc": "120 of 294",
                    "file": "real n_frames=%d, simulated n_frames=%d" % (C["real"]["n_frames"], C["iphone_v2"]["n_frames"]), "ok": C["real"]["n_frames"] == 120, "src": "fit/arkit_compare.json"})


def maps():
    """Section 4b table (lines 109-113): median over the 10 frame panels of MAD-sigma / RMS."""
    import glob
    import numpy as np
    vals = {}
    for f in sorted(glob.glob(str(R / "maps" / "s*.json"))):
        d = json.load(open(f))
        for var, fr in d.items():
            for frame, regs in fr.items():
                for reg, m in regs.items():
                    if isinstance(m, dict) and "mad_sigma_mm" in m:
                        vals.setdefault((reg, var), []).append((Path(f).stem, m["mad_sigma_mm"], m["rms_mm"]))
    rows = {109: "flat", 110: "plate_rim", 111: "small_object_proxy", 112: "edge_band"}
    # doc rows are 110-113 in the file (header at 108-109); locate by label
    labels = {"flat": "| flat |", "plate rim": "| plate rim |", "small-object proxy": "| small-object proxy |", "edge band": "| edge band |"}
    reg_of = {"flat": "flat", "plate rim": "plate_rim", "small-object proxy": "small_object_proxy", "edge band": "edge_band"}
    for ln in range(100, 125):
        if not L(ln).startswith("| "):
            continue
        cells = table_cells(ln)
        if cells[0] in reg_of:
            for ci, var in enumerate(("lidar", "v3p", "v3a")):
                v = re.findall(NUM, cells[1 + ci])
                pts = vals[(reg_of[cells[0]], var)]
                check("C12", ln, f"4b {cells[0]} {var} MAD", v[0], float(np.median([p[1] for p in pts])), "maps/s903*.json median over 10 panels")
                check("C12", ln, f"4b {cells[0]} {var} RMS", v[1], float(np.median([p[2] for p in pts])), "maps/s903*.json median over 10 panels")


# ---------------------------------------------------------------------------------------------------------------- Sections 5 and 10 (volume)
def vol(name):
    return J(f"volume/{name}/summary.json")


def cell_triples(cell: str):
    return re.findall(r"(" + NUM + r") \[(" + NUM + r"), (" + NUM + r")\]", cell)


def cell_plain(cell: str):
    return re.findall(NUM, cell)


def line_triples_vs(cid, line, expected, label, src, start="", end=""):
    tri = triples(line, start, end)
    if len(tri) != len(expected):
        RESULTS.append({"id": cid, "line": line, "label": f"{label}: triple count", "doc": len(tri), "file": len(expected), "ok": False, "src": src})
        return
    for k, (t, e) in enumerate(zip(tri, expected)):
        check_triple(cid, line, f"{label} #{k + 1}", t, e, src)


HT1 = "flat (height tertile 1, <= 34 mm)"
HT3 = "tall (height tertile 3, > 41 mm)"


def P(js, key, split="all"):
    return js["paired"][key][split]


def section5():
    ma, ab = vol("main_all"), vol("abl_all")
    md, mt = vol("main_dev"), vol("main_test")
    # setup counts, line 117/118
    mb = re.search(r"baseline here is (" + NUM + r") % \[(" + NUM + r"), (" + NUM + r")\] over 57 scenes", L(118))
    if mb:
        check_triple("C13", 118, "iphone_v2 baseline strict APE (SAM, 57 scenes)", mb.groups(), ma["arms"]["lidar_sam"]["strict_median_ape"], "volume/main_all arms.lidar_sam")
    m = re.search(r"(\d+) scenes / (\d+) scored items; DEV = scene number % 4 in 0,1 = (\d+) scenes / (\d+) items, TEST (\d+) / (\d+)\)", L(117))
    if m:
        got = (57, 172, md["arms"]["lidar_sam"]["n_scenes"], md["arms"]["lidar_sam"]["n_items"], mt["arms"]["lidar_sam"]["n_scenes"], mt["arms"]["lidar_sam"]["n_items"])
        RESULTS.append({"id": "C14", "line": 117, "label": "scene / item counts", "doc": str(tuple(int(x) for x in m.groups())), "file": str(got), "ok": tuple(int(x) for x in m.groups()) == got, "src": "volume/main_{all,dev,test}"})
    ht = ma["height_tertiles_mm"]
    for v, f in zip(re.findall(r"\(<= (\d+) / \d+-(\d+) / > \d+ mm", L(118))[0], ht):
        check("C13", 118, "height tertile cut (mm)", v, f, "volume/main_all height_tertiles_mm")
    # thin split count (the 'selected NO item' sentence)
    for name, js in (("main_all", ma), ("main_dev", md), ("main_test", mt)):
        n = js["paired"]["v3p_sam - lidar_sam"]["thin (< 15 mm tall)"]["n"]
        RESULTS.append({"id": "C13", "line": 118, "label": f"items with GT height < 15 mm in {name} (doc: 'selected NO item')", "doc": "0", "file": n, "ok": n == 0, "src": f"volume/{name} paired thin split"})
    # table lines 124-129
    labels = {"iphone_v2": ("lidar_sam", "lidar_gt", ma), "lidar_v3 plate (primary)": ("v3p_sam", "v3p_gt", ma), "lidar_v3 class defaults": ("v3_sam", "v3_gt", ma),
              "lidar_v3 arkit_room": ("v3a_sam", "v3a_gt", ma), "TrueDepth (td)": ("td_sam", "td_gt", ab), "noise-free LiDAR grid": ("lidclean_sam", "lidclean_gt", ma)}
    for ln in range(120, 131):
        if not L(ln).startswith("| "):
            continue
        cells = table_cells(ln)
        if cells[0] in labels:
            sam, gt, js = labels[cells[0]]
            for cell, exp, lab in ((cells[1], js["arms"][sam]["strict_median_ape"], "SAM APE"), (cells[2], js["arms"][gt]["strict_median_ape"], "GT APE"),
                                   (cells[3], js["arms"][sam]["signed_bias_median"], "signed SAM"), (cells[4], js["arms"][sam]["dish_median_ape"], "dish APE SAM")):
                t = cell_triples(cell)
                check_triple("C15", ln, f"5 table {cells[0]} {lab}", t[0], exp, f"volume/{'abl_all' if js is ab else 'main_all'} arms")
    # paired bullets
    v = "v3p_sam - lidar_sam"
    line_triples_vs("C16", 132, [P(ma, v)["delta_median"], P(ma, v)["delta_mean"], P(ma, "v3p_gt - lidar_sam")["delta_median"], P(ma, v, "bowl")["delta_median"], P(ma, v, "plate")["delta_median"],
                                P(ma, v, "small (GT vol tertile 1)")["delta_median"], P(ma, v, "large (tertile 3)")["delta_median"], P(ma, v, HT1)["delta_median"], P(ma, v, HT3)["delta_median"]],
                    "5 v3p - iphone_v2 (3rd triple = v3p_gt - lidar_SAM)", "volume/main_all paired")
    v = "v3_sam - lidar_sam"
    line_triples_vs("C17", 133, [P(ma, v)["delta_median"], P(ma, v)["delta_mean"], P(ma, v, "bowl")["delta_median"]], "5 v3 defaults - iphone_v2", "volume/main_all paired")
    v = "v3a_sam - lidar_sam"
    line_triples_vs("C18", 134, [P(ma, v)["delta_median"], P(ma, v)["delta_mean"], P(ma, v, "plate")["delta_median"], P(ma, v, HT3)["delta_median"]], "5 arkit_room - iphone_v2", "volume/main_all paired")
    # line 135 plain numbers
    s = L(135)
    m = re.search(r"\(\+(" + NUM + r") %\); v3 plate \+(" + NUM + r") %, noise-free grid \+(" + NUM + r") %.*v3 defaults \+(" + NUM + r") %; arkit_room stays at \+(" + NUM + r") %\)\. Dish signed median (" + NUM + r") -> (" + NUM + r") %", s)
    if m:
        a_ = ma["arms"]
        for g, f, lab in ((1, a_["lidar_sam"]["signed_bias_median"][0], "iphone_v2 signed"), (2, a_["v3p_sam"]["signed_bias_median"][0], "v3p signed"), (3, a_["lidclean_sam"]["signed_bias_median"][0], "noise-free signed"),
                          (4, a_["v3_sam"]["signed_bias_median"][0], "v3 defaults signed"), (5, a_["v3a_sam"]["signed_bias_median"][0], "arkit_room signed"),
                          (6, a_["lidar_sam"]["dish_signed_median"][0], "dish signed iphone_v2"), (7, a_["v3p_sam"]["dish_signed_median"][0], "dish signed v3p")):
            check("C19", 135, lab, m.group(g), f, "volume/main_all arms")
    else:
        RESULTS.append({"id": "PARSE", "line": 135, "label": "signed sentence", "doc": None, "file": None, "ok": False, "src": "parse"})
    # line 136 dot density
    m = re.search(r"all scenes\): (" + NUM + r") / (" + NUM + r") / (" + NUM + r") %", L(136))
    if m:
        for g, arm in ((1, "v3p_g16_sam"), (2, "v3p_sam"), (3, "v3p_g36_sam")):
            check("C25", 136, f"dot density APE {arm}", m.group(g), ab["arms"][arm]["strict_median_ape"][0], "volume/abl_all arms")
    line_triples_vs("C25", 136, [P(ab, "v3p_g16_sam - v3p_sam")["delta_median"], P(ab, "v3p_g16_sam - v3p_sam", "plate")["delta_median"], P(ab, "v3p_g16_sam - v3p_sam", "plate")["delta_mean"],
                                P(ab, "v3p_g36_sam - v3p_sam")["delta_median"]], "5 dot density", "volume/abl_all paired")
    # line 137 ablations
    m = re.search(r"no texture leak (" + NUM + r") % \(= v3p\), no anchor noise/bias (" + NUM + r") % \(", L(137))
    if m:
        check("C26", 137, "no texture leak APE", m.group(1), ab["arms"]["v3p_noleak_sam"]["strict_median_ape"][0], "volume/abl_all arms")
        check("C26", 137, "no anchor noise APE", m.group(2), ab["arms"]["v3p_noanchornoise_sam"]["strict_median_ape"][0], "volume/abl_all arms")
    line_triples_vs("C26", 137, [P(ab, "v3p_noanchornoise_sam - v3p_sam")["delta_median"]], "5 ablation noanchornoise - v3p", "volume/abl_all paired")
    # line 140-142 conclusions
    line_triples_vs("C22", 140, [P(ma, "lidar_gt - lidar_sam")["delta_median"], P(ma, "v3p_gt - v3p_sam")["delta_median"], P(ma, "v3_gt - v3_sam")["delta_median"], P(ma, "v3a_gt - v3a_sam")["delta_median"]],
                    "5 GT - SAM per sensor", "volume/main_all paired")
    m = re.search(r"\((" + NUM + r") vs (" + NUM + r")\)", L(140))
    if m:
        check("C22", 140, "TrueDepth GT APE", m.group(1), ab["arms"]["td_gt"]["strict_median_ape"][0], "volume/abl_all arms")
        check("C22", 140, "TrueDepth SAM APE", m.group(2), ab["arms"]["td_sam"]["strict_median_ape"][0], "volume/abl_all arms")
    line_triples_vs("C23", 141, [P(ma, "lidar_sam - lidclean_sam")["delta_median"], P(ma, "lidar_sam - lidclean_sam")["delta_mean"], P(ma, "v3p_sam - lidclean_sam")["delta_median"], P(ma, "v3p_sam - lidclean_sam")["delta_mean"]],
                    "5 depth matters", "volume/main_all paired")
    line_triples_vs("C24", 142, [P(ab, "td_sam - lidar_sam")["delta_median"], P(ab, "td_gt - lidar_gt")["delta_median"], P(ab, "td_sam - v3p_sam")["delta_median"], P(ab, "td_gt - v3p_gt")["delta_median"]],
                    "5 TrueDepth vs LiDAR", "volume/abl_all paired")


def section10():
    va, vd, vt = vol("v3b_all"), vol("v3b_dev"), vol("v3b_test")
    ma, md, mt = vol("main_all"), vol("main_dev"), vol("main_test")
    rows = {"iphone_v2": ("lidar_sam", "lidar_gt"), "v3 plate (uncalibrated noise)": ("v3_sam", "v3_gt"), "v3b low bias (0.5 mm)": ("v3b_low_sam", "v3b_low_gt"), "v3b nominal (1.5 mm)": ("v3b_nom_sam", "v3b_nom_gt"),
            "v3b high bias (4.8 mm)": ("v3b_high_sam", "v3b_high_gt"), "v3b nominal, 36x36 dots": ("v3b_nom_g36_sam", "v3b_nom_g36_gt"), "noise-free LiDAR grid": ("lidclean_sam", "lidclean_gt")}
    alt = {"v3 plate (uncalibrated noise)": ("v3p_sam", "v3p_gt")}          # what the row would be if it were the v3 PLATE preset
    def vals_for(cells, arms, files):
        out = []
        sam, gt = arms
        (fa, fd, ft) = files
        for ci, (js, key) in enumerate(((fa, "strict_median_ape"), (fa, "signed_bias_median"), (fd, "strict_median_ape"), (fd, "signed_bias_median"), (ft, "strict_median_ape"), (ft, "signed_bias_median"))):
            c = cells[1 + ci]
            if "[" in c:
                t = cell_triples(c)
                exp = [js["arms"][sam][key], js["arms"][gt][key]]
                out += [(t[k], exp[k]) for k in range(2)]
            else:
                p = cell_plain(c)
                exp = [js["arms"][sam][key][0], js["arms"][gt][key][0]]
                out += [((p[k], None, None), (exp[k], None, None)) for k in range(2)]
        return out
    files_main = (va, vd, vt)
    files_alt = (ma, md, mt)
    for ln in range(215, 228):
        if not L(ln).startswith("| "):
            continue
        cells = table_cells(ln)
        if cells[0] not in rows:
            continue
        arms = rows[cells[0]]
        for k, (t, e) in enumerate(vals_for(cells, arms, files_main)):
            check("C27" if cells[0].startswith("v3 plate") else "C28", ln, f"10 table {cells[0]} cell{k}", t[0], e[0], "volume/v3b_{all,dev,test} arms")
        if cells[0] in alt:
            ok_alt = all(abs(float(t[0]) - e[0]) <= 0.5 * 10 ** (-dec(t[0])) + 1e-9 for t, e in vals_for(cells, alt[cells[0]], files_alt))
            RESULTS.append({"id": "C27", "line": ln, "label": "does the row 'v3 plate (uncalibrated noise)' equal the v3 PLATE preset (v3p) arms? (it equals the class-defaults 'v3' arms)",
                            "doc": "v3 plate", "file": "matches v3p arms: %s" % ok_alt, "ok": ok_alt, "src": "volume/main_{all,dev,test} arms v3p_*"})
    # paired lines 228-232
    def trip3(line, start, end=""):
        return triples(line, start, end)
    s228 = L(228)
    # ALL SAM
    exp_all = [P(va, f"v3b_{k}_sam - lidar_sam")["delta_median"] for k in ("low", "nom", "high")]
    tri = triples(228, "SAM masks, ALL:", "GT masks:")
    for k in range(3):
        check_triple("C29", 228, f"10 v3b - iphone_v2 SAM ALL {('low', 'nominal', 'high')[k]}", tri[k], exp_all[k], "volume/v3b_all paired")
    tri = triples(228, "GT masks:", "DEV SAM:")
    for k, b in enumerate(("low", "nom", "high")):
        check_triple("C16", 228, f"10 v3b GT masks (file: {b}_gt - lidar_SAM)", tri[k], P(va, f"v3b_{b}_gt - lidar_sam")["delta_median"], "volume/v3b_all paired")
        RESULTS.append({"id": "C16", "line": 228, "label": f"like-for-like contrast v3b_{b}_gt - lidar_gt (all) delta of medians", "doc": "n/a", "file": P(va, f"v3b_{b}_gt - lidar_gt")["delta_median"] if f"v3b_{b}_gt - lidar_gt" in va["paired"] else "not in file", "ok": True, "src": "volume/v3b_all paired"})
    tri = triples(228, "DEV SAM:", "TEST SAM:")
    for k, b in enumerate(("low", "nom", "high")):
        check_triple("C29", 228, f"10 v3b - iphone_v2 DEV SAM {b}", tri[k], P(vd, f"v3b_{b}_sam - lidar_sam")["delta_median"], "volume/v3b_dev paired")
    tri = triples(228, "TEST SAM:")
    for k, b in enumerate(("low", "nom", "high")):
        check_triple("C29", 228, f"10 v3b - iphone_v2 TEST SAM {b}", tri[k], P(vt, f"v3b_{b}_sam - lidar_sam")["delta_median"], "volume/v3b_test paired")
    # 229: v3b - noise-free
    tri = triples(229)
    exp = [P(va, f"v3b_{b}_sam - lidclean_sam")["delta_median"] for b in ("low", "nom", "high")] + [P(va, "lidar_sam - lidclean_sam")["delta_median"]]
    for k in range(4):
        check_triple("C29", 229, f"10 v3b - noise-free {('low', 'nominal', 'high', 'iphone_v2')[k]}", tri[k], exp[k], "volume/v3b_all paired")
    # 230: bias levels
    tri = triples(230)
    exp = [P(va, "v3b_high_sam - v3b_nom_sam")["delta_median"], P(va, "v3b_low_sam - v3b_nom_sam")["delta_median"]]
    for k in range(2):
        check_triple("C30", 230, f"10 bias level {('high - nominal', 'low - nominal')[k]}", tri[k], exp[k], "volume/v3b_all paired")
    m = re.search(r"the signed bias does \(\+(" + NUM + r") / \+(" + NUM + r") / \+(" + NUM + r") %\)", L(230))
    if m:
        for g, b in enumerate(("low", "nom", "high")):
            check("C30", 230, f"signed bias {b}", m.group(g + 1), va["arms"][f"v3b_{b}_sam"]["signed_bias_median"][0], "volume/v3b_all arms")
    # 231: GT - SAM
    tri = triples(231, "GT masks - SAM masks")
    exp = [P(va, "v3b_low_gt - v3b_low_sam")["delta_median"], P(va, "v3b_nom_gt - v3b_nom_sam")["delta_median"], P(va, "v3b_high_gt - v3b_high_sam")["delta_median"], P(va, "lidar_gt - lidar_sam")["delta_median"]]
    for k in range(4):
        check_triple("C22", 231, f"10 GT - SAM {('low', 'nominal', 'high', 'iphone_v2')[k]}", tri[k], exp[k], "volume/v3b_all paired")
    # 232
    m = re.search(r"(" + NUM + r") vs (" + NUM + r") APE; paired v3b_nom_g36 - iphone_v2 (" + NUM + r") \[(" + NUM + r"), (" + NUM + r")\]", L(232))
    if m:
        check("C31", 232, "36x36 APE", m.group(1), va["arms"]["v3b_nom_g36_sam"]["strict_median_ape"][0], "volume/v3b_all arms")
        check("C31", 232, "24x24 nominal APE", m.group(2), va["arms"]["v3b_nom_sam"]["strict_median_ape"][0], "volume/v3b_all arms")
        check_triple("C31", 232, "36x36 - iphone_v2", (m.group(3), m.group(4), m.group(5)), P(va, "v3b_nom_g36_sam - lidar_sam")["delta_median"], "volume/v3b_all paired")


# ---------------------------------------------------------------------------------------------------------------- Sections 8-9 (v3b calibration)
def parse_md_table(path: Path):
    rows, header = {}, None
    for line in open(path):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if set(cells[0]) <= set("-") and cells[0]:
            continue
        key = cells[0] or cells[1]
        rows[key] = dict(zip(header, cells))
    return rows


def first_float(cell: str):
    m = re.search(NUM, cell)
    return float(m.group(0)) if m else None


def section8_9():
    rep = parse_md_table(R / "calib" / "report_final.md")
    colmap = {"real": "real", "noise-free grid": "clean", "iphone_v2": "sim_lidar", "v3 defaults": "sim_v3", "v3 plate": "sim_v3p", "v3b nominal": "f_nom"}
    order = ["real", "noise-free grid", "iphone_v2", "v3 defaults", "v3 plate", "v3b nominal"]
    for ln in range(193, 208):
        if not L(ln).startswith("| "):
            continue
        cells = table_cells(ln)
        pid = cells[0]
        if pid == "" and "targets passed" in cells[1]:
            exp = ["", "3/14", "3/14", "4/14", "4/14", "11/14"]
            mdrow = rep["targets passed"]
            for k, name in enumerate(order[1:]):
                f = mdrow[colmap[name]]
                RESULTS.append({"id": "C32", "line": ln, "label": f"9 targets passed {name}", "doc": cells[2 + k] if len(cells) > 2 + k else None, "file": f,
                                "ok": re.search(NUM, cells[3 + k]).group(0) == f.split("/")[0], "src": "calib/report_final.md"})
            continue
        if pid not in ("P1", "P2", "P3a", "P3b", "P4a", "P4b", "P5a", "P5b", "P6", "P7a", "P7b", "P8"):
            continue
        for k, name in enumerate(order):
            cell = cells[2 + k]
            if pid == "P6":
                dv = re.findall(NUM, cell)
                ids = ("P6a", "P6b", "P6c")
                mdv = [first_float(rep[i][colmap[name]]) for i in ids]
                if name in ("noise-free grid",):
                    for d_, m_, i in zip(dv, mdv, ids):
                        check("C32", ln, f"9 {i} {name}", d_, m_, "calib/report_final.md")
                else:
                    for d_, m_, i in zip(dv, mdv, ids):
                        check("C32", ln, f"9 {i} {name}", d_, m_, "calib/report_final.md")
                if name == "v3b nominal":
                    flags = [rep[i][colmap[name]].split()[-1] for i in ids]
                    RESULTS.append({"id": "C32", "line": ln, "label": "9 P6 v3b nominal verdict", "doc": "PASS", "file": " ".join(flags), "ok": all(f == "PASS" for f in flags), "src": "calib/report_final.md"})
                continue
            m_ = first_float(rep[pid][colmap[name]]) if rep[pid][colmap[name]] not in ("n/a", "n/a n/a") else None
            dv = re.findall(NUM, cell)
            if m_ is None:
                RESULTS.append({"id": "C32", "line": ln, "label": f"9 {pid} {name}", "doc": cell, "file": rep[pid][colmap[name]], "ok": "n/a" in cell, "src": "calib/report_final.md"})
                continue
            check("C32", ln, f"9 {pid} {name}", dv[0], m_, "calib/report_final.md")
            if name == "v3b nominal":
                flag = rep[pid][colmap[name]].split()[-1]
                RESULTS.append({"id": "C32", "line": ln, "label": f"9 {pid} v3b nominal verdict", "doc": cell.split()[-1], "file": flag, "ok": cell.split()[-1] == flag, "src": "calib/report_final.md"})
    # 8.1 declared real targets (lines 160-167) vs labelfree_plate real group
    S = J("labelfree_plate/summary.json")["real"]["stats"]
    def st(k):
        return S[k]
    t = re.search(r"(" + NUM + r") mm \[(" + NUM + r"), (" + NUM + r")\]; by range 0.2-0.3 / 0.3-0.4 / 0.4-0.5 m: (" + NUM + r") / (" + NUM + r") / (" + NUM + r")", L(160))
    if t:
        check("C33", 160, "P1 mean", t.group(1), st("patch_rms_med_mm")["mean"], "labelfree_plate/summary.json real")
        check("C33", 160, "P1 min", t.group(2), st("patch_rms_med_mm")["min"], "labelfree_plate/summary.json real")
        check("C33", 160, "P1 max", t.group(3), st("patch_rms_med_mm")["max"], "labelfree_plate/summary.json real")
        for g, k in zip((4, 5, 6), ("patch_rms_z0.2-0.3_mm", "patch_rms_z0.3-0.4_mm", "patch_rms_z0.4-0.5_mm")):
            check("C33", 160, f"P1 {k}", t.group(g), st(k)["mean"], "labelfree_plate/summary.json real")
    t = re.search(r"\| (" + NUM + r") mm \|", L(161))
    if t:
        check("C33", 161, "P2", t.group(1), st("acc_sigma_hp_mm")["mean"], "labelfree_plate/summary.json real")
    t = re.search(r"(" + NUM + r") \[(" + NUM + r"), (" + NUM + r")\]; (" + NUM + r") mm\^2 \[(" + NUM + r"), (" + NUM + r")\]", L(162))
    if t:
        check_triple("C33", 162, "P3 slope", t.groups()[:3], [st("psd_slope_high")[k] for k in ("mean", "min", "max")], "labelfree_plate/summary.json real")
        check_triple("C33", 162, "P3 level", t.groups()[3:], [st("psd_level_0p3_mm2")[k] for k in ("mean", "min", "max")], "labelfree_plate/summary.json real")
    t = re.search(r"\| (" + NUM + r") px; (" + NUM + r") \|", L(163))
    if t:
        check("C33", 163, "P4 width", t.group(1), st("edge_width_med_px")["mean"], "labelfree_plate/summary.json real")
        check("C33", 163, "P4 share", t.group(2), st("edge_frac_le_1p5")["mean"], "labelfree_plate/summary.json real")
    t = re.search(r"\| (" + NUM + r"); (" + NUM + r") \|", L(164))
    if t:
        check("C33", 164, "P5 rank", t.group(1), st("edge_rgb_rank_mean")["mean"], "labelfree_plate/summary.json real")
        check("C33", 164, "P5 corr", t.group(2), st("corr_gd_gi")["mean"], "labelfree_plate/summary.json real")
    t = re.search(r"\| (" + NUM + r") / (" + NUM + r") / (" + NUM + r") \|", L(165))
    if t:
        for g, k in zip((1, 2, 3), ("conf2_frac", "conf1_frac", "conf0_frac")):
            check("C33", 165, f"P6 {k}", t.group(g), st(k)["mean"], "labelfree_plate/summary.json real")
    t = re.search(r"\| (" + NUM + r"); (" + NUM + r") mm \|", L(166))
    if t:
        check("C33", 166, "P7 clustering", t.group(1), st("lowconf_clustered_frac")["mean"], "labelfree_plate/summary.json real")
        check("C33", 166, "P7 residual", t.group(2), st("lowconf_abs_res_mm")["mean"], "labelfree_plate/summary.json real")
    t = re.search(r"\| (" + NUM + r") mm \|", L(167))
    if t:
        check("C33", 167, "P8", t.group(1), st("tmp_c2_b3-6cm_sigma_mm")["mean"], "labelfree_plate/summary.json real")
    # line 210: ARKit room scale for v3b, iphone_v2, v3 plate
    def ak(name):
        d = J(f"{name}/lidarsim_arkit_stats.json")
        bp = {r["sigma_px"]: r["0-2mm"]["slope_low_on_ref"] for r in d["c_bandpass_survival"]["rows"]}
        return {"edge": d["b_edge_profile"]["all"]["lowres"], "slope": d["b_edge_profile"]["rgb_edge_following"]["corr_low_vs_rgb_rigid_offset_removed"]["slope"], "bp": bp,
                "sp": d["d_confidence"]["spearman_with_conf"]}
    real, v2, v3p, v3b = ak("arkit"), ak("arkit_sim_iphone_v2"), ak("arkit_sim_v3_plate"), ak("arkit_sim_v3b_nom")
    s = L(210)
    t = re.search(r"width real (" + NUM + r") px, iphone_v2 (" + NUM + r"), v3 plate (" + NUM + r"), v3b (" + NUM + r") FAIL", s)
    if t:
        for g, d_ in zip(t.groups(), (real, v2, v3p, v3b)):
            check("C34", 210, "A1 edge width", g, d_["edge"]["width_10_90_px_median_profile"], "arkit*/lidarsim_arkit_stats.json")
    t = re.search(r"bleed fg / bg (" + NUM + r") / (" + NUM + r") px vs real (" + NUM + r") / (" + NUM + r")", s)
    if t:
        check("C34", 210, "v3b fg bleed", t.group(1), v3b["edge"]["fg_bleed_px"], "arkit_sim_v3b_nom")
        check("C34", 210, "v3b bg bleed", t.group(2), v3b["edge"]["bg_bleed_px"], "arkit_sim_v3b_nom")
        check("C34", 210, "real fg bleed", t.group(3), real["edge"]["fg_bleed_px"], "arkit")
        check("C34", 210, "real bg bleed", t.group(4), real["edge"]["bg_bleed_px"], "arkit")
    t = re.search(r"slope real (" + NUM + r"), v2 (" + NUM + r"), v3 plate (" + NUM + r"), v3b (" + NUM + r") PASS", s)
    if t:
        for g, d_ in zip(t.groups(), (real, v2, v3p, v3b)):
            check("C34", 210, "A2 slope", g, d_["slope"], "arkit*")
    t = re.search(r"A3 band-pass survival \(0.75 / 1.5 / 3 px, bumps < 2 mm\) real (" + NUM + r") / (" + NUM + r") / (" + NUM + r"), v2 (" + NUM + r") / (" + NUM + r") / (" + NUM + r"), v3b (" + NUM + r") / (" + NUM + r") / (" + NUM + r")", s)
    if t:
        g = t.groups()
        for k, d_ in enumerate((real, v2, v3b)):
            for j, sg in enumerate((0.75, 1.5, 3.0)):
                check("C34", 210, f"A3 band-pass sigma {sg}", g[3 * k + j], d_["bp"][sg], "arkit*")
    t = re.search(r"A4 Spearman\(conf, abs error\) real (" + NUM + r"), v2 (" + NUM + r"), v3b (" + NUM + r") PASS; \(conf, edge distance\) real (" + NUM + r"), v2 (" + NUM + r"), v3b (" + NUM + r") PASS", s)
    if t:
        g = t.groups()
        for k, d_ in enumerate((real, v2, v3b)):
            check("C34", 210, "A4 Spearman abs err", g[k], d_["sp"]["abs_err"]["all_px"], "arkit*")
            check("C34", 210, "A4 Spearman edge dist", g[3 + k], d_["sp"]["edge_dist_px"]["all_px"], "arkit*")
    # line 170: temporal numbers quoted again
    F = J("arkit_full/lidarsim_arkit_stats.json")
    pooled = {r["lag"]: r for r in F["e_temporal"]["pooled_over_scenes"]}
    t = re.search(r"apart: (" + NUM + r") / (" + NUM + r") / (" + NUM + r") / (" + NUM + r") / (" + NUM + r") \(", L(170))
    if t:
        for g, lag in zip(t.groups(), (1, 2, 3, 5, 8)):
            check("C06", 170, f"temporal raw lag {lag}", g, pooled[lag]["r_warp_raw"], "arkit_full JSON e_temporal.pooled_over_scenes")
    # line 212: persistence in simulated scans (pixel-weighted over 12 scenes)
    def terr(name):
        d = J(f"terr/{name}.json")
        out = []
        for lag in ("1", "2", "3"):
            n = sum(v[lag]["n"] for v in d.values())
            out.append(sum(v[lag]["r"] * v[lag]["n"] for v in d.values()) / n)
        return out
    s = L(212)
    t = re.search(r"iphone_v2 (" + NUM + r") / (" + NUM + r") / (" + NUM + r"), v3 plate (" + NUM + r") / (" + NUM + r") / (" + NUM + r"), v3b low / nominal / high (" + NUM + r") / (" + NUM + r") / (" + NUM + r"), (" + NUM + r") / (" + NUM + r") / (" + NUM + r"), (" + NUM + r") / (" + NUM + r") / (" + NUM + r");", s)
    if t:
        g = t.groups()
        for k, name in enumerate(("iphone_v2", "v3p", "f_low", "f_nom", "f_high")):
            e = terr(name)
            for j in range(3):
                check("C35", 212, f"terr {name} lag {j + 1}", g[3 * k + j], e[j], "terr/*.json pixel-weighted")
    t = re.search(r"\(0.1 / 0.3 / 0.9 s.*?\) (" + NUM + r") / (" + NUM + r") / (" + NUM + r")\.", s)
    if t:
        for g, lag in zip(t.groups(), (1, 3, 8)):
            check("C35", 212, f"real ARKit temporal lag {lag}", g, pooled[lag]["r_warp_raw"], "arkit_full JSON e_temporal.pooled_over_scenes")


# ---------------------------------------------------------------------------------------------------------------- Section 11 (budget)
def section11():
    B = J("budget/main/table.json")
    BL = J("budget/bias_levels/table.json")
    comp = {"support": "support", "top": "top", "side": "side", "bottom_vis": "bottom_vis", "hidden": "hidden", "hidden_model": "hidden_model", "far": "far", "shell": "shell", "mesh_closing": "mesh_closing",
            "TOTAL signed": "TOTAL (signed %)", "strict APE": "strict APE %", "group hidden + hidden_model": "group: hidden (hidden+hidden_model)"}
    cols = [("rung B, all items", "lidar"), ("rung B, all items", "v3b_nom"), ("rung B, all items", "lidclean"), ("rung P, all items", "lidar"), ("rung P, all items", "v3b_nom"), ("rung P, all items", "lidclean")]
    for ln in range(240, 254):
        if not L(ln).startswith("| "):
            continue
        cells = table_cells(ln)
        if cells[0] not in comp:
            continue
        for k, (sect, sens) in enumerate(cols):
            e = B[sect][comp[cells[0]]][sens]
            c = cells[1 + k]
            if "[" in c:
                t = cell_triples(c)[0]
                check_triple("C36", ln, f"11 {cells[0]} {sect[:6]} {sens}", t, (e["median"], e["lo"], e["hi"]), "budget/main/table.json")
            else:
                check("C36", ln, f"11 {cells[0]} {sect[:6]} {sens}", re.findall(NUM, c)[0], e["median"], "budget/main/table.json")
    # line 237 path counts
    pc = B["path_counts"]
    m = re.search(r"iphone_v2 (\d+) carve / (\d+) plane-closing \(rung B\) and (\d+) / (\d+) \(rung P\); v3b nominal (\d+) / (\d+) and (\d+) / (\d+); noise-free LiDAR grid (\d+) / (\d+) and (\d+) / (\d+)", L(237))
    if m:
        got = (pc["B"]["lidar"]["carve"], pc["B"]["lidar"]["plane"], pc["P"]["lidar"]["carve"], pc["P"]["lidar"]["plane"], pc["B"]["v3b_nom"]["carve"], pc["B"]["v3b_nom"]["plane"],
               pc["P"]["v3b_nom"]["carve"], pc["P"]["v3b_nom"]["plane"], pc["B"]["lidclean"]["carve"], pc["B"]["lidclean"]["plane"], pc["P"]["lidclean"]["carve"], pc["P"]["lidclean"]["plane"])
        RESULTS.append({"id": "C37", "line": 237, "label": "11 path counts", "doc": str(tuple(int(x) for x in m.groups())), "file": str(got), "ok": tuple(int(x) for x in m.groups()) == got, "src": "budget/main/table.json path_counts"})
    # line 254 paired
    s = L(254)
    rb = B["rung B paired"]
    rp = B["rung P paired"]
    bpart = s[s.find("rung B:"):s.find("rung P:")]
    ppart = s[s.find("rung P:"):s.find("Bias levels")]
    for lab, key in (("support", "support"), ("top", "top"), ("hidden", "hidden"), ("far", "far"), ("shell", "shell"), ("TOTAL", "TOTAL (signed %)")):
        m = re.search(lab + r" (" + NUM + r") \[(" + NUM + r"), (" + NUM + r")\]", bpart)
        if m:
            e = rb[key]["v3b_nom"]
            check_triple("C38", 254, f"11 paired rung B {lab}", m.groups(), (e["median"], e["lo"], e["hi"]), "budget/main/table.json rung B paired")
    for lab, key in (("top", "top"), ("hidden", "hidden"), ("shell", "shell"), ("deep", "deep"), ("TOTAL", "TOTAL (signed %)")):
        m = re.search(lab + r" (" + NUM + r") \[(" + NUM + r"), (" + NUM + r")\]", ppart)
        if m:
            e = rp[key]["v3b_nom"]
            check_triple("C38", 254, f"11 paired rung P {lab}", m.groups(), (e["median"], e["lo"], e["hi"]), "budget/main/table.json rung P paired")
    bl = BL["rung B, all items"]
    for lab, key in (("hidden", "hidden"), ("far", "far"), ("shell", "shell"), ("hidden group", "group: hidden (hidden+hidden_model)"), ("TOTAL", "TOTAL (signed %)")):
        m = re.search(lab + r" \+?(" + NUM + r") / \+?(" + NUM + r") / \+?(" + NUM + r")[,:]", s[s.find("Bias levels"):])
        if m:
            for g, sens in zip(m.groups(), ("v3b_low", "v3b_nom", "v3b_high")):
                check("C39", 254, f"11 bias level {lab} {sens}", g, bl[key][sens]["median"], "budget/bias_levels/table.json")


# ---------------------------------------------------------------------------------------------------------------- plate-only information (owner scope rule 2026-12-03)
INFO: list[dict] = []


def info(key: str, value, src: str):
    INFO.append({"key": key, "value": value, "src": src})


def plates_info():
    """Plate-only values that are already inside the committed summaries (paired 'plate' / 'bowl' splits carry median_a / median_b)."""
    import csv as _csv
    import numpy as np
    ma, ab, va = vol("main_all"), vol("abl_all"), vol("v3b_all")
    seen = {}
    for js, tag in ((ma, "main_all"), (ab, "abl_all"), (va, "v3b_all")):
        for key, splits in js["paired"].items():
            a_, b_ = key.split(" - ")
            for sp in ("all", "plate", "bowl"):
                p = splits.get(sp)
                if p and p.get("n"):
                    seen[(a_, sp)] = (p["median_a"], p["n"], p["n_scenes"], tag)
                    seen[(b_, sp)] = (p["median_b"], p["n"], p["n_scenes"], tag)
    for arm in ("lidar_sam", "v3p_sam", "v3_sam", "v3a_sam", "lidclean_sam", "td_sam", "lidar_gt", "v3p_gt", "v3_gt", "v3a_gt", "lidclean_gt", "td_gt",
                "v3b_low_sam", "v3b_nom_sam", "v3b_high_sam", "v3b_nom_g36_sam", "v3b_low_gt", "v3b_nom_gt", "v3b_high_gt"):
        out = {sp: seen.get((arm, sp)) for sp in ("all", "plate", "bowl")}
        info(f"median strict APE by split, arm {arm} (value, n items, n scenes, file)", out, "volume/*/summary.json paired median_a / median_b")
    # error maps, plate scenes only (3 of the 5 scenes)
    dish = {r["scene"]: r["dish"] for r in _csv.DictReader(open(ROOT / "results" / "corrfit_policy" / "sensor_lidar_scenes.csv"))}
    import glob
    vals = {}
    for f in sorted(glob.glob(str(R / "maps" / "s*.json"))):
        sid = Path(f).stem
        d = json.load(open(f))
        for var, fr in d.items():
            for frame, regs in fr.items():
                for reg, m in regs.items():
                    if isinstance(m, dict) and "mad_sigma_mm" in m:
                        vals.setdefault((reg, var, dish[sid]), []).append((m["mad_sigma_mm"], m["rms_mm"]))
    for reg in ("flat", "plate_rim", "small_object_proxy", "edge_band"):
        row = {}
        for var in ("lidar", "v3p", "v3a"):
            p = vals[(reg, var, "plate")]
            row[var] = {"n_panels": len(p), "mad_sigma_mm": float(np.median([x[0] for x in p])), "rms_mm": float(np.median([x[1] for x in p]))}
        info(f"error maps, PLATE scenes only (s903000, s903004, s903008; 6 panels), region {reg}", row, "maps/s903*.json")
    # terr plate-only (persistence)
    def terr(name, keep):
        d = J(f"terr/{name}.json")
        out = []
        for lag in ("1", "2", "3"):
            n = sum(v[lag]["n"] for k, v in d.items() if keep(Path(k).name))
            out.append(sum(v[lag]["r"] * v[lag]["n"] for k, v in d.items() if keep(Path(k).name)) / n)
        return out
    for name in ("iphone_v2", "v3p", "f_low", "f_nom", "f_high"):
        info(f"persistence lag1/2/3, PLATE scenes only of the 12 DEV scenes, {name}", {"plate": terr(name, lambda s: dish.get(s) == "plate"), "bowl": terr(name, lambda s: dish.get(s) == "bowl")}, "terr/*.json pixel-weighted")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, default=None)
    a = ap.parse_args(argv)
    arkit()
    labelfree()
    plate_table()
    section3()
    maps()
    section5()
    section10()
    section8_9()
    section11()
    plates_info()
    for r in RESULTS:
        if r["id"] != "PARSE":
            r["id"] = "L%s" % r["line"]
    bad = [r for r in RESULTS if not r["ok"]]
    print("checks: %d, mismatches at the document's rounding: %d" % (len(RESULTS), len(bad)))
    for r in bad:
        print("  MISMATCH %s line %s %s: doc %s file %s (%s)" % (r["id"], r["line"], r["label"], r["doc"], r["file"], r["src"]))
    print("\nplate-only information (not checks):")
    for i in INFO:
        print("  %s: %s" % (i["key"], json.dumps(i["value"], default=float)))
    if a.json:
        a.json.write_text(json.dumps({"checks": RESULTS, "info": INFO}, indent=1, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
