#!/usr/bin/env python3
"""Mutation check of pipeline/tools/fullplates_noise.py against the unit tests pipeline/tests/test_fullplates_noise.py (hand-made rows only).

Each mutant is one deliberate defect (a text replacement in a copy of the tool: a bin edge closed on the wrong side, the h floor dropped, the unit factor changed, plates counted as items, the pick of T4 inverted
or taken as a median of medians, the window of T6 open or without tolerance, a weight of the bootstrap changed, the row rule weakened, a header mixed up, ...).  The unit tests run against the copy through
FULLPLATES_NOISE_FILE; a mutant is killed if any of them fails.  The unmutated tool must pass first.

    python3 pipeline/tools/fullplates_noise_mutants.py     writes results/fullplates/noise/mutants.json (about 20 s with 6 parallel workers)
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "pipeline/tools/fullplates_noise.py"
TESTS = REPO / "pipeline/tests/test_fullplates_noise.py"
OUT = REPO / "results/fullplates/noise/mutants.json"
SRC = TOOL.read_text()

# (name, text to find in the tool, replacement); the first occurrence is replaced
M = [
 ("bins_right_closed", 'return np.searchsorted(e, x, side="right") - 1', 'return np.searchsorted(e, x, side="left") - 1'),
 ("decile_edge_goes_low", 'return np.searchsorted(np.asarray(edges, float), np.asarray(x, float), side="right")', 'return np.searchsorted(np.asarray(edges, float), np.asarray(x, float), side="left")'),
 ("no_h_floor", 'd["r"] = sigma / np.maximum(h, H_FLOOR_MM)', 'd["r"] = sigma / h'),
 ("unit_factor", "return 10.0 * (np.asarray(v, float) - np.asarray(ref, float)) / np.asarray(area_cm2, float)", "return 1.0 * (np.asarray(v, float) - np.asarray(ref, float)) / np.asarray(area_cm2, float)"),
 ("delta_sign", 'd["delta"] = thickness(arms["CV"], arms["C2"], A)', 'd["delta"] = thickness(arms["C2"], arms["CV"], A)'),
 ("c1_weight", "W_C1 = 0.75 ", "W_C1 = 0.25 "),
 ("c1_swapped", "log_blend(vp, vc, W_C1)", "log_blend(vc, vp, W_C1)"),
 ("ape_no_abs", "return 100.0 * np.abs(np.asarray(v, float) - vt) / vt", "return 100.0 * (np.asarray(v, float) - vt) / vt"),
 ("few_inclusive", 'out = {"items": n, "plates": int(d["plate"].nunique()), "few": bool(n < FEW_ITEMS)}', 'out = {"items": n, "plates": int(d["plate"].nunique()), "few": bool(n <= FEW_ITEMS)}'),
 ("plates_are_items", 'out = {"items": n, "plates": int(d["plate"].nunique())', 'out = {"items": n, "plates": int(len(d))'),
 ("plane_share_per_item", '100.0 * float(d.groupby("plate", sort=False)["plane"].first().mean())', '100.0 * float(d["plane"].mean())'),
 ("pick_worst", "arm = PICK_ARMS[int(np.argmin(meds))]", "arm = PICK_ARMS[int(np.argmax(meds))]"),
 ("t4_mean_not_median", "return float(np.median(chosen)), picks, used, few", "return float(np.mean(chosen)), picks, used, few"),
 ("t4_median_of_bin_medians", "return float(np.median(chosen)), picks, used, few", "return float(np.median([np.median(chosen[idx == k]) for k in range(nbins) if (idx == k).any()])), picks, used, few"),
 ("tie_order", 'PICK_ARMS = ("CV", "C2", "C1") ', 'PICK_ARMS = ("C1", "C2", "CV") '),
 ("window_open", "<= width + TOL]", "< width]"),
 ("window_no_tol", "<= width + TOL]", "<= width]"),
 ("pool_60_exclusive", '(d["vt"] >= REAL_MIN_ML)', '(d["vt"] > REAL_MIN_ML)'),
 ("pool_any_sensor", 'return d[(d["sensor"] == "ip") & (d["vt"] >= REAL_MIN_ML)]', 'return d[(d["vt"] >= REAL_MIN_ML)]'),
 ("wmedian_rank", "lo, hi = (total + 1) // 2, total // 2 + 1", "lo, hi = (total + 1) // 2, total // 2"),
 ("seed_off", "np.random.default_rng(seed).integers", "np.random.default_rng(seed + 1).integers"),
 ("slope_includes_ties", "    ok = dx != 0\n", "    ok = np.ones(len(dx), bool)\n"),
 ("sigma_12_inclusive", 'sub = ds[ds["sigma"] < SLOPE_SIGMA_MAX]', 'sub = ds[ds["sigma"] <= SLOPE_SIGMA_MAX]'),
 ("hold_kept", 'keep = (raw["hold"] == 0) & raw["set"].isin(USE_SETS)', 'keep = raw["set"].isin(USE_SETS)'),
 ("set_d_kept", 'keep = (raw["hold"] == 0) & raw["set"].isin(USE_SETS)', 'keep = (raw["hold"] == 0)'),
 ("usable_ge1", "& (true > 1.0)", "& (true >= 1.0)"),
 ("edge_4_5", "SIGMA_EDGES = (0.0, 3.0, 4.5,", "SIGMA_EDGES = (0.0, 3.0, 5.0,"),
 ("r_edge_missing", "R_EDGES = (0.0, 0.1, 0.15, 0.2,", "R_EDGES = (0.0, 0.1, 0.2,"),
 ("share_le_strict", "np.mean(x <= SIGMA_LOW_MM)", "np.mean(x < SIGMA_LOW_MM)"),
 ("share_gt_inclusive", "np.mean(x > SIGMA_GATE_MM)", "np.mean(x >= SIGMA_GATE_MM)"),
 ("t1_band_edge", 'b = s[(s["vt"] >= lo) & (s["vt"] < hi)]', 'b = s[(s["vt"] >= lo) & (s["vt"] <= hi)]'),
 ("t1_band_lo_open", 'b = s[(s["vt"] >= lo) & (s["vt"] < hi)]', 'b = s[(s["vt"] > lo) & (s["vt"] < hi)]'),
 ("ape_mean", 'out[f"ape_{a}"] = float(np.median(d[f"ape_{a}"].to_numpy()))', 'out[f"ape_{a}"] = float(np.mean(d[f"ape_{a}"].to_numpy()))'),
 ("quartiles", "np.percentile(w[col].to_numpy(float), [25, 50, 75])", "np.percentile(w[col].to_numpy(float), [20, 50, 80])"),
 ("capture_ignored", "d[\"set\"].isin(sets) & d[\"capture\"].isin(caps) & (d[\"sensor\"] == sensor)", "d[\"set\"].isin(sets) & (d[\"sensor\"] == sensor)"),
 ("t0_includes_A", '("FIT T0 iphone_v2", ("B",), ("T0",), "ip")', '("FIT T0 iphone_v2", ("A", "B"), ("T0",), "ip")'),
 ("decile_edges_11", "[k / 10 for k in range(1, 10)]", "[k / 11 for k in range(1, 10)]"),
 ("stock_identity_dropped", "    if diff > TOL:", "    if False:"),
 ("scene_check_dropped", "        check_scene(sc)", "        pass"),
 ("ci_90", "np.percentile(fin, [2.5, 97.5])", "np.percentile(fin, [5, 95])"),
 ("theil_mean", "return float(np.median((y[j] - y[i]) / dx))", "return float(np.mean((y[j] - y[i]) / dx))"),
 ("real_diff_check_dropped", "    if max(diffs.values()) > TOL:", "    if False:"),
 ("shift_first_item_only", 'rec[f"real_{label}_mean"] = float(grp[col].mean())', 'rec[f"real_{label}_mean"] = float(grp[col].iloc[0])'),
 ("chain_delta_stock", 'float(thickness(r["carve_ml"], r["plane_ml"], A))', 'float(thickness(r["stock_ml"], r["plane_ml"], A))'),
 ("note_check_off", "return len(data) >= NOTE_BYTES and hashlib.sha256(data[:NOTE_BYTES]).hexdigest() == NOTE_SHA256", "return True"),
 ("duplicate_check_dropped", '    if use.duplicated(["celltag", "scene", "item_id"]).any():', "    if False:"),
 ("sigma_const_dropped", '    if (plate["dual_sigma_mm"].nunique() > 1).any():', "    if False:"),
 ("hold_family_check_dropped", '    if hold_families is not None and set(', "    if False and set("),
 ("weights_not_product", "w0 = m[i] * m[j]", "w0 = m[i] + m[j]"),
 ("cluster_by_item", "_, cidx = np.unique(np.asarray(cluster).astype(str), return_inverse=True)", "_, cidx = np.unique(np.arange(len(x)).astype(str), return_inverse=True)"),
 ("sigma_cells_items_plates", 'x = plates.loc[plates["cell"] == c, "sigma"].to_numpy(float)', 'x = d.loc[d["cell"] == c, "sigma"].to_numpy(float)'),
 ("paste_partial_ignores_missing", "    if missing:\n        raise ValueError", "    if False:\n        raise ValueError"),
 ("dirty_ok", '    if st["code_dirty"] and not allow_dirty:', '    if False:'),
 ("signed_mean", 'out["signed_CV"], out["signed_C2"] = float(np.median(d["sgn_CV"].to_numpy())), float(np.median(d["sgn_C2"].to_numpy()))', 'out["signed_CV"], out["signed_C2"] = float(np.mean(d["sgn_CV"].to_numpy())), float(np.mean(d["sgn_C2"].to_numpy()))'),
 ("thickness_mean", 'out["d_c_mm"], out["d_p_mm"], out["delta_mm"] = (float(np.median(d[c].to_numpy())) for c in ("dc", "dp", "delta"))', 'out["d_c_mm"], out["d_p_mm"], out["delta_mm"] = (float(np.mean(d[c].to_numpy())) for c in ("dc", "dp", "delta"))'),
 ("sigma_median_mean", 'out["sigma_mm"], out["h_mm"] = float(np.median(d["sigma"].to_numpy())), float(np.median(d["h"].to_numpy()))', 'out["sigma_mm"], out["h_mm"] = float(np.mean(d["sigma"].to_numpy())), float(np.mean(d["h"].to_numpy()))'),
 ("t1_few_inclusive", "                if len(grp) < FEW_ITEMS:\n                    few_parts.append(grp)", "                if len(grp) <= FEW_ITEMS:\n                    few_parts.append(grp)"),
 ("t1_order_ascending", "key=lambda t: (-len(t[1]), t[0])", "key=lambda t: (len(t[1]), t[0])"),
 ("render_swap_dc_dp", 'nf(r["d_c_mm"], 2), nf(r["d_p_mm"], 2), nf(r["delta_mm"], 2), nf(r["vt_ml"])])', 'nf(r["d_p_mm"], 2), nf(r["d_c_mm"], 2), nf(r["delta_mm"], 2), nf(r["vt_ml"])])'),
 ("render_t5_interval_swapped", 'nf(r["slope"], 3), iv(r["lo"], r["hi"], 3)]', 'nf(r["slope"], 3), iv(r["hi"], r["lo"], 3)]'),
 ("render_t6_delta_dc", 'nf(r["delta_mm"], 2), mi(r, "delta"), nf(r["d_c_mm"], 2), mi(r, "d_c"), nf(r["d_p_mm"], 2), mi(r, "d_p"),', 'nf(r["d_c_mm"], 2), mi(r, "delta"), nf(r["delta_mm"], 2), mi(r, "d_c"), nf(r["d_p_mm"], 2), mi(r, "d_p"),'),
 ("render_t4_gain_sign", '[x for k, _ in VARIANTS for x in (nf(r[f"{k}_median"]), sf(r[f"{k}_gain_pp"]))]', '[x for k, _ in VARIANTS for x in (sf(r[f"{k}_gain_pp"]), nf(r[f"{k}_median"]))]'),
 ("render_cells_q", '*(nf(r[f"q{p:02d}"], 2) for p in QUANTILES)', '*(nf(r[f"q{p:02d}"], 2) for p in reversed(QUANTILES))'),
 ("ref_plates_items", 'out = {"sim_items": int(len(w)), "sim_plates": int(w["plate"].nunique())', 'out = {"sim_items": int(len(w)), "sim_plates": int(len(w))'),
 ("t5_pairs_all", 'rows.append({"set": name, "quantity": label, "items": int(len(sub)), "plates": int(sub["plate"].nunique()), "scenes": n_scenes, "pairs": int(len(i)),', 'rows.append({"set": name, "quantity": label, "items": int(len(sub)), "plates": int(sub["plate"].nunique()), "scenes": n_scenes, "pairs": int(len(sub) * (len(sub) - 1) // 2),'),

]


def run_tests(path: Path) -> int:
    env = dict(os.environ, FULLPLATES_NOISE_FILE=str(path))
    p = subprocess.run([sys.executable, "-m", "pytest", str(TESTS), "-x", "-q", "-p", "no:cacheprovider"], cwd=REPO / "pipeline", env=env, capture_output=True, text=True)
    return p.returncode


def one(m, tmp: Path):
    name, old, new = m
    if SRC.count(old) < 1:
        return name, "not applicable (the text to replace is missing)"
    d = tmp / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "fullplates_noise.py").write_text(SRC.replace(old, new, 1))
    return name, ("killed" if run_tests(d / "fullplates_noise.py") != 0 else "SURVIVED")


def main() -> int:
    if run_tests(TOOL) != 0:
        print("REFUSED: the unmutated tool does not pass its unit tests")
        return 2
    with tempfile.TemporaryDirectory() as t:
        with cf.ThreadPoolExecutor(6) as ex:
            res = list(ex.map(lambda m: one(m, Path(t)), M))
    rec = {"tool": "pipeline/tools/fullplates_noise.py", "tool_sha256": hashlib.sha256(TOOL.read_bytes()).hexdigest(), "tests": "pipeline/tests/test_fullplates_noise.py",
           "tests_sha256": hashlib.sha256(TESTS.read_bytes()).hexdigest(), "mutants": len(M), "killed": sum(r == "killed" for _, r in res),
           "not_killed": {n: r for n, r in res if r != "killed"}, "names": [n for n, _ in res]}
    OUT.write_text(json.dumps(rec, indent=1) + "\n")
    print(f"mutants {rec['mutants']}, killed {rec['killed']}, not killed {list(rec['not_killed'])}")
    return 0 if rec["killed"] == rec["mutants"] else 1


if __name__ == "__main__":
    sys.exit(main())
