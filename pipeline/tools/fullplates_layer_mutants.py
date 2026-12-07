"""Mutation check of eval.fullplates_layer (docs/FULL_PLATES.md, stage 3).

    python -m tools.fullplates_layer_mutants [--out ../results/fullplates/stage3/mutants.json] [--only M01,M07]

Every mutant is one hand-made change of the module's source (an exact text is replaced, once); the unit tests of tests/test_fullplates_layer.py (`-k test_unit_`, hand-made numbers only) are run
against the changed copy, which the test file loads through the environment variable FULLPLATES_LAYER_FILE.  A mutant is KILLED when the tests fail, SURVIVED when they pass.  The unchanged
module must pass first.  The counts are written as they are; nothing is dropped from the list when it survives.  One process at a time.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODULE = REPO / "pipeline/eval/fullplates_layer.py"
TESTS = REPO / "pipeline/tests/test_fullplates_layer.py"

MUTANTS = [
    ("M01", "layer: the floor 0.2 V dropped", "    return np.maximum(v - np.asarray(t_mm, float) * np.asarray(area_cm2, float) / 10.0, FLOOR_FRAC * v)", "    return v - np.asarray(t_mm, float) * np.asarray(area_cm2, float) / 10.0"),
    ("M02", "shell: the floor 0.2 V dropped", "    return np.maximum(v - np.asarray(t_mm, float) * np.asarray(iface_cm2, float) / 10.0, FLOOR_FRAC * v)", "    return v - np.asarray(t_mm, float) * np.asarray(iface_cm2, float) / 10.0"),
    ("M03", "the floor fraction 0.2 changed to 0.25", "FLOOR_FRAC = 0.2 ", "FLOOR_FRAC = 0.25 "),
    ("M04", "layer: wrong unit factor (area / 100 instead of / 10)", "np.asarray(area_cm2, float) / 10.0, FLOOR_FRAC * v)", "np.asarray(area_cm2, float) / 100.0, FLOOR_FRAC * v)"),
    ("M05", "shell: wrong unit factor (no division by 10)", "np.asarray(iface_cm2, float) / 10.0, FLOOR_FRAC * v)", "np.asarray(iface_cm2, float) / 1.0, FLOOR_FRAC * v)"),
    ("M06", "L6: the footprint and the boundary area swapped", "        return shell(vc, t, S)\n    if cid == \"L7\":", "        return shell(vc, t, A)\n    if cid == \"L7\":"),
    ("M07", "L7: the footprint used instead of the boundary area", "        return shell(vc, k * s, S)", "        return shell(vc, k * s, A)"),
    ("M08", "L2: k used as the thickness, sigma not read", "        return layer(vc, k * s, A)", "        return layer(vc, k, A)"),
    ("M09", "L4: blend weight on the carve term instead of the plane term", "        return log_blend(vp, layer(vc, t, A), w)", "        return log_blend(layer(vc, t, A), vp, w)"),
    ("M10", "L8: blend weight on the carve term instead of the plane term", "        return log_blend(vp, shell(vc, t, S), w)", "        return log_blend(shell(vc, t, S), vp, w)"),
    ("M11", "L5: the factor (1 + g) moved from the plane term to the carve term", "        return log_blend((1.0 + g) * layer(vp, tp, A), layer(vc, t, A), w)", "        return log_blend(layer(vp, tp, A), (1.0 + g) * layer(vc, t, A), w)"),
    ("M12", "L3: the sign of g flipped", "        return (1.0 + g) * layer(vp, t, A)", "        return (1.0 - g) * layer(vp, t, A)"),
    ("M13", "L1 floored at 1 mL (the declaration floors inside the blends only)", "        (t,) = params\n        return layer(vc, t, A)", "        (t,) = params\n        return np.maximum(layer(vc, t, A), 1.0)"),
    ("M14", "list order: L2 and L6 swapped", 'CAND_ORDER = ("L1", "L2", "L6", "L7", "L3", "L4", "L8", "L5")', 'CAND_ORDER = ("L1", "L6", "L2", "L7", "L3", "L4", "L8", "L5")'),
    ("M15", "list order: L3 and L4 swapped", 'CAND_ORDER = ("L1", "L2", "L6", "L7", "L3", "L4", "L8", "L5")', 'CAND_ORDER = ("L1", "L2", "L6", "L7", "L4", "L3", "L8", "L5")'),
    ("M16", "list order reversed", 'CAND_ORDER = ("L1", "L2", "L6", "L7", "L3", "L4", "L8", "L5")', 'CAND_ORDER = ("L5", "L8", "L4", "L3", "L7", "L6", "L2", "L1")'),
    ("M17", "L8 counted as a one-number candidate", '"L4": 2, "L8": 2, "L5": 4}', '"L4": 2, "L8": 1, "L5": 4}'),
    ("M18", "selection window made exclusive", "    near = [c for c in pool if scores[c] <= scores[best] + window + TOL]", "    near = [c for c in pool if scores[c] < scores[best] + window]"),
    ("M19", "selection window without the tolerance of 1e-9", "    near = [c for c in pool if scores[c] <= scores[best] + window + TOL]", "    near = [c for c in pool if scores[c] <= scores[best] + window]"),
    ("M20", "selection: the best candidate taken as the highest score", "    best = min(pool, key=lambda c: (scores[c], CAND_ORDER.index(c)))\n    near", "    best = max(pool, key=lambda c: (scores[c], CAND_ORDER.index(c)))\n    near"),
    ("M21", "window not re-formed: formed from the best score of ALL candidates", "    near = [c for c in pool if scores[c] <= scores[best] + window + TOL]",
     "    top = min(scores[c] for c in CAND_ORDER if c in scores)\n    near = [c for c in pool if scores[c] <= top + window + TOL]"),
    ("M22", "more than three candidates examined", "MAX_EXAMINED = 3 ", "MAX_EXAMINED = 4 "),
    ("M23", "success: an upper end at zero accepted", '"pass": bool(d["hi"] < 0)}', '"pass": bool(d["hi"] <= 0)}'),
    ("M24", "success reads the lower end of the interval", '"pass": bool(d["hi"] < 0)}', '"pass": bool(d["lo"] < 0)}'),
    ("M25", "success against C2 only", 'def success_of(diff_family: dict, cid: str, refs=("C2", "P2")) -> dict:', 'def success_of(diff_family: dict, cid: str, refs=("C2",)) -> dict:'),
    ("M26", "guard 1 limit loosened to 2 points", "G1_PP, G2_PP = 1.0, 1.0", "G1_PP, G2_PP = 2.0, 1.0"),
    ("M27", "guard 1 made exclusive", '"diff": c - r, "ok": bool(c - r <= limit + TOL)}', '"diff": c - r, "ok": bool(c - r < limit)}'),
    ("M28", "guard 1 band limit moved to 100 mL", "BIG_ML = FB.BIG_ML ", "BIG_ML = 100.0 "),
    ("M29", "guard 1: the item at exactly 80 mL left out", 'm = SS.table_mask(fit, "T2", sen) & (vt >= big)', 'm = SS.table_mask(fit, "T2", sen) & (vt > big)'),
    ("M30", "guard 2 against R0 instead of C1", '    c, r = _med_ape(vols[cid], vt), _med_ape(vols["C1"], vt)', '    c, r = _med_ape(vols[cid], vt), _med_ape(vols["R0"], vt)'),
    ("M31", "guard 2 limit loosened to 3 points", "G1_PP, G2_PP = 1.0, 1.0", "G1_PP, G2_PP = 1.0, 3.0"),
    ("M32", "guard 3 compares signed medians instead of absolute values", '"ok": bool(abs(sc) <= abs(s2) + TOL)}', '"ok": bool(sc <= s2 + TOL)}'),
    ("M33", "guard 3 made strict", '"ok": bool(abs(sc) <= abs(s2) + TOL)}', '"ok": bool(abs(sc) < abs(s2))}'),
    ("M34", "guard 4 made inclusive (equal medians accepted)", '"cand": c, "c2": r, "ok": bool(c < r)}', '"cand": c, "c2": r, "ok": bool(c <= r)}'),
    ("M35", "guard 4 bands: 20 to 40 mL instead of 10 to 20 mL", 'SMALL_BANDS = ("<10", "10-20")', 'SMALL_BANDS = ("<10", "20-40")'),
    ("M36", "guard 3 replicate shares: absolute value dropped", "fail[sen] = valid[sen] & (np.abs(sc) > np.abs(c2[sen]) + TOL)", "fail[sen] = valid[sen] & (sc > c2[sen] + TOL)"),
    ("M37", "guard 3 replicate shares: seeds swapped between family and scene clusters", "def guard3_shares(fit: pd.DataFrame, outs: dict, cids, B: int = B_DEFAULT, seeds=(SEED_FAMILY, SEED_SCENE)) -> dict:",
     "def guard3_shares(fit: pd.DataFrame, outs: dict, cids, B: int = B_DEFAULT, seeds=(SEED_SCENE, SEED_FAMILY)) -> dict:"),
    ("M38", "guard 3 replicate shares: empty replicates counted as no failure instead of left out", "valid[sen] = np.isfinite(sc) & np.isfinite(c2[sen])", "valid[sen] = np.ones(len(sc), bool)"),
    ("M39", "in-sample instead of out-of-fold: each fold picks its numbers on all rows", "        g, obj = fit_grid_point(apes, train)\n        test = fam == f", "        g, obj = fit_grid_point(apes, np.ones(len(vt), bool))\n        test = fam == f"),
    ("M40", "scene leakage rule dropped: only the family is left out", "        train = (~test) & (~shares_scene) & (~test_scenes)", "        train = (~test)"),
    ("M41", "scene rule reads only the scenes of the left-out rows, not the scene map", "        train = (~test) & (~shares_scene) & (~test_scenes)", "        train = (~test) & (~test_scenes)"),
    ("M42", "scene rule reads only the scene map, not the scenes of the left-out rows", "        train = (~test) & (~shares_scene) & (~test_scenes)", "        train = (~test) & (~shares_scene)"),
    ("M43", "HOLD families accepted among the FIT rows", "    if bad:\n        raise ValueError(f\"HOLD families among the FIT rows: {bad}\")", "    if False:\n        raise ValueError(f\"HOLD families among the FIT rows: {bad}\")"),
    ("M44", "sigma constancy per (cell, plate) not checked", '    if (g["min"] != g["max"]).any():', "    if False:"),
    ("M45", "a negative interface area accepted", "if not np.isfinite(S).all() or not (S >= 0).all():", "if not np.isfinite(S).all():"),
    ("M46", "P2: mean instead of median of the log ratios", "        b = float(np.median(np.log(vt[train] / SP.floor(vs[train]))))", "        b = float(np.mean(np.log(vt[train] / SP.floor(vs[train]))))"),
    ("M47", "tie rule: the minimum instead of the earliest point within 1e-9", "    return int(np.flatnonzero(objs <= objs.min() + tol)[0])", "    return int(np.argmin(objs))"),
    ("M48", "fit objective: mean instead of median APE", "    objs = np.median(apes[:, train], axis=1)", "    objs = np.mean(apes[:, train], axis=1)"),
    ("M49", "tolerance of the comparisons at a limit removed (0 instead of 1e-9)", "TOL = FB.TOL ", "TOL = 0.0 "),
    ("M50", "grid of L1 shortened (0.5 mm missing)", "T_LAYER = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0)", "T_LAYER = (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0)"),
    ("M51", "grid of L3 without t = 0", "T_L3 = (0.0,) + T_LAYER", "T_L3 = T_LAYER"),
    ("M52", "grid of L5: the loops nested in another order", '"L5": (T_L5, T_L5, G_L5, W_BLEND)}', '"L5": (W_BLEND, G_L5, T_L5, T_L5)}'),
    ("M53", "expectation (a): lower limit moved to 1.5 mm", "A_T_LO, A_T_HI = 2.0, 3.0", "A_T_LO, A_T_HI = 1.5, 3.0"),
    ("M54", "expectation (e2): margin made inclusive", '    add("e2", bool(margin < E_MARGIN_PP),', '    add("e2", bool(margin <= E_MARGIN_PP),'),
    ("M55", "expectation (g): condition made inclusive", '    cond = all(sa[s]["median_below"] > sa[s]["median_rest"] for s in SENSORS)', '    cond = all(sa[s]["median_below"] >= sa[s]["median_rest"] for s in SENSORS)'),
    ("M56", "expectation (g): condition needs one sensor model only", '    cond = all(sa[s]["median_below"] > sa[s]["median_rest"] for s in SENSORS)', '    cond = any(sa[s]["median_below"] > sa[s]["median_rest"] for s in SENSORS)'),
    ("M57", "expectation (f1): below the simulated d made inclusive of equality", 'F_D_LO - TOL <= d <= F_D_HI + TOL and d < r["sim_d_carve_ge80_ip"]', 'F_D_LO - TOL <= d <= F_D_HI + TOL and d <= r["sim_d_carve_ge80_ip"]'),
    ("M58", "transfer: the layer counted as seen from a quarter of the simulated one", "SIM_FRACTION_SEEN = 0.5 ", "SIM_FRACTION_SEEN = 0.25 "),
    ("M59", "real cells: d of the carve with the sign flipped", "    d_carve, d_plane = FB.equivalent_thickness(vc, vt, A), FB.equivalent_thickness(vp, vt, A)", "    d_carve, d_plane = FB.equivalent_thickness(vt, vc, A), FB.equivalent_thickness(vp, vt, A)"),
    ("M60", "real cells: the footprint used where sigma belongs (L2)", '    X = {"vc": vc, "vp": vp, "area": A, "sigma": s, "iface": np.full(len(vc), np.nan)}', '    X = {"vc": vc, "vp": vp, "area": A, "sigma": A, "iface": np.full(len(vc), np.nan)}'),
    ("M61", "real cells: sigma consistency between the two runs not checked", '        if got["auto"]["gate"]["sigma_mm"] != got["carve"]["gate"]["sigma_mm"]:', "        if False:"),
    ("M62", "real cells: volume tolerance loosened to 1 mL", "def build_real_cells(runs: Path = REAL_RUNS, cells_csv: Path = REAL_CELLS_PUB, tol_ml: float = 1e-9) -> tuple:", "def build_real_cells(runs: Path = REAL_RUNS, cells_csv: Path = REAL_CELLS_PUB, tol_ml: float = 1.0) -> tuple:"),
    ("M63", "Spearman: ties ranked by position instead of by their mean", "    r[order] = np.repeat(start + (counts + 1) / 2.0, counts)", "    r[order] = np.repeat(start + 1.0, counts)"),
    ("M64", "quartile bins: an edge value goes to the lower bin", '    b = np.searchsorted(edges, q, side="right")', '    b = np.searchsorted(edges, q, side="left")'),
    ("M65", "identity tolerance loosened to 1e-3", "RTOL_IDENTITY = 1e-9", "RTOL_IDENTITY = 1e-3"),
    ("M66", "later stages do not check the certified loop", '    if j.get("loop_sha256") != loop_sha256():', "    if False:"),
    ("M67", "later stages do not check that the identity gate passed", '    if not j.get("all_equal"):', "    if False:"),
    ("M68", "HOLD stage allowed to run twice", '    if (out / "hold3.json").exists() or list(out.glob("hold3_*.csv")):', "    if False:"),
    ("M69", "HOLD stage without the commit check of the decision record", "    bad = [] if allow_dirty else FB.uncommitted(need, repo)", "    bad = []"),
    ("M70", "HOLD stage without a decision record in the document", '    if "## 10. Decision record" not in Path(doc).read_text():', "    if False:"),
    ("M71", "HOLD target: the worst-scoring candidate instead of the best", "    return min((c for c in CAND_ORDER if c in scores), key=lambda c: (scores[c], CAND_ORDER.index(c)))", "    return max((c for c in CAND_ORDER if c in scores), key=lambda c: (scores[c], CAND_ORDER.index(c)))"),
    ("M72", "rows file depends on the clock (gzip mtime)", "fileobj=buf, mtime=0)", "fileobj=buf, mtime=1)"),
    ("M73", "rows stage does not check stage 1's recorded hashes", '    if s1_sha != s1_src["sha256"] or s1_csv != s1_src["csv_sha256"]:', "    if False:"),
    ("M74", "duplicate source keys accepted by the merge", "    if src.duplicated(key).any():\n        raise ValueError(\"duplicate (cell, scene, item) keys in the source rows\")", "    if False:\n        raise ValueError(\"duplicate (cell, scene, item) keys in the source rows\")"),
    ("M75", "the declaration check always passes", "        return FB.sha256_bytes(declaration_block(doc).encode()) == DECL3_SHA256", "        return True"),
    ("M76", "the selection window widened to one point", "WINDOW_PP = 0.5 ", "WINDOW_PP = 1.0 "),
    ("M77", "score tables of the seed read-out: lidar table replaced by the iphone table", "SCORE_TABLES = SS.SCORE_TABLES", 'SCORE_TABLES = (("T2", "ip"), ("T2", "ip"))'),
    ("M78", "validation plates: the older plates used instead of C_T2_ip in unit_data", '    for unit in ("C_T2_ip", "D_T0_ip", "D_T2_ip"):\n        d = rows.units[unit].reset_index(drop=True)', '    for unit in ("C_T2_ip", "D_T0_ip", "D_T2_ip"):\n        d = rows.units["D_T2_ip" if unit == "C_T2_ip" else unit].reset_index(drop=True)'),
    ("M80", "L5: blend weight on the carve term instead of the plane term", "        return log_blend((1.0 + g) * layer(vp, tp, A), layer(vc, t, A), w)", "        return log_blend(layer(vc, t, A), (1.0 + g) * layer(vp, tp, A), w)"),
    ("M79", "out-of-fold arms taken from the all-rows fit for the FIT units", '    out = {cid: np.asarray(fits[cid]["oof"], float) for cid in CAND_ORDER}', '    out = {cid: candidate(cid, fits[cid]["deployed"]["params"], inputs(fit)) for cid in CAND_ORDER}'),
]


def run_tests(module_file: Path | None, k: str = "test_unit_") -> tuple[int, str]:
    """pytest on the unit tests; `module_file` (a changed copy of the module) is loaded through FULLPLATES_LAYER_FILE.  The copy sits in a scratch tree `pipeline/eval/` with the folders `results` and `docs`
    linked to those of the repository, so that its REPO constant resolves as it does for the real module."""
    env = dict(os.environ)
    env.pop("FULLPLATES_LAYER_FILE", None)
    if module_file is not None:
        env["FULLPLATES_LAYER_FILE"] = str(module_file)
    r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", "-k", k, str(TESTS)], cwd=str(REPO / "pipeline"), env=env, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def failing_test(text: str) -> str:
    m = re.search(r"^FAILED (\S+)", text, re.M)
    if m:
        return m.group(1).split("::")[-1]
    m = re.search(r"^ERROR (\S+)", text, re.M)
    return m.group(1).split("::")[-1] if m else ""


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=REPO / "results/fullplates/stage3/mutants.json")
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    src = MODULE.read_text()
    want = {x for x in a.only.split(",") if x}
    t0 = time.time()
    rc, txt = run_tests(None)
    if rc != 0:
        raise SystemExit("the unchanged module does not pass its unit tests:\n" + txt[-2000:])
    n_unit = int(re.search(r"(\d+) passed", txt).group(1))
    rows = []
    with tempfile.TemporaryDirectory() as td:
        for mid, what, old, new in MUTANTS:
            if want and mid not in want:
                continue
            n = src.count(old)
            if n != 1:
                raise SystemExit(f"mutant {mid}: the text to replace occurs {n} times (it must occur once)")
            f = Path(td) / "pipeline/eval/fullplates_layer.py"
            f.parent.mkdir(parents=True, exist_ok=True)
            for d in ("results", "docs"):
                if not (Path(td) / d).exists():
                    (Path(td) / d).symlink_to(REPO / d)
            f.write_text(src.replace(old, new))
            t1 = time.time()
            rc, txt = run_tests(f)
            rows.append({"id": mid, "what": what, "old": old.strip(), "new": new.strip()[:300], "killed": rc != 0, "killed_by": failing_test(txt), "seconds": round(time.time() - t1, 1)})
            print(mid, "KILLED by " + rows[-1]["killed_by"] if rc != 0 else "SURVIVED", flush=True)
    rec = {"module_sha256": hashlib.sha256(MODULE.read_bytes()).hexdigest(), "module": "pipeline/eval/fullplates_layer.py", "tests": "pipeline/tests/test_fullplates_layer.py", "selection": "-k test_unit_ (hand-made numbers only)",
           "unit_tests_passing_on_the_unchanged_module": n_unit, "mutants": len(rows), "killed": int(sum(r["killed"] for r in rows)), "survived": [r["id"] for r in rows if not r["killed"]], "rows": rows,
           "note": ("Two replacements are not in the list because they give the same module: the list order replaced by the id order L1 to L8 (ties are only broken inside groups of equal numbers of fitted numbers, "
                    "and both orders agree there), and L7 with the boundary area and sigma swapped (the product k s S does not change). History of the runs: a trial run of the first version killed 77 of 79 (one survivor was "
                    "the algebraically equal swap in L7, replaced by the M07 now listed; the other was a duplicate-key check that a later merge validation repeats, now tested by its message); the first full run of "
                    "the committed version killed 78 of 79 (M10 survived because a blend weight of 0.5 is symmetric); the test of L8 now uses 0.75, M80 was added, and this file is the run after that change."),
           "seconds": round(time.time() - t0, 1)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rec, indent=1))
    print(f"{rec['killed']} of {rec['mutants']} mutants killed; survived: {rec['survived']}")


if __name__ == "__main__":
    main(sys.argv[1:])
