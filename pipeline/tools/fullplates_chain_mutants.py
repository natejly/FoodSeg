"""Mutation check of eval.fullplates_chain (docs/FULL_PLATES_CHAIN.md, stage 2).

    python -m tools.fullplates_chain_mutants [--out ../results/fullplates/stage2/mutants_chain.json] [--only M01,M07] [--check]

Every mutant is one hand-made change of the module's source (an exact text is replaced, once); the unit tests of tests/test_fullplates_chain.py (`-k test_unit_`, hand-made numbers only) are run
against the changed copy, which the test file loads through the environment variable FULLPLATES_CHAIN_FILE.  A mutant is KILLED when the tests fail, SURVIVED when they pass.  The unchanged module
must pass first.  The counts are written as they are; nothing is dropped from the list when it survives.  One process at a time.  `--check` only verifies that every text to replace occurs once.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODULE = REPO / "pipeline/eval/fullplates_chain.py"
TESTS = REPO / "pipeline/tests/test_fullplates_chain.py"

MUTANTS = [
    ("M01", "a missed item gets volume 1 mL instead of 0 in every arm", '    out = {a: np.zeros(len(df)) for a in arms}', '    out = {a: np.ones(len(df)) for a in arms}'),
    ("M02", "R0 floored at 1 mL (the declaration scores R0 unfloored)", '    return {"R0": vs, "CV": vc, "C2": vp, "C1": log_blend(vp, vc, W_C1)', '    return {"R0": SP.floor(vs), "CV": vc, "C2": vp, "C1": log_blend(vp, vc, W_C1)'),
    ("M03", "C2 floored at 1 mL", '"CV": vc, "C2": vp, "C1": log_blend(vp, vc, W_C1)', '"CV": vc, "C2": SP.floor(vp), "C1": log_blend(vp, vc, W_C1)'),
    ("M04", "CV floored at 1 mL", '"R0": vs, "CV": vc, "C2": vp, "C1": log_blend(vp, vc, W_C1)', '"R0": vs, "CV": SP.floor(vc), "C2": vp, "C1": log_blend(vp, vc, W_C1)'),
    ("M05", "wrong weight on the plane volume in C1", 'W_C1, W_BL25, W_BL50 = 0.75, 0.25, 0.5', 'W_C1, W_BL25, W_BL50 = 0.5, 0.25, 0.5'),
    ("M06", "plane and carve volumes swapped in C1", '"C1": log_blend(vp, vc, W_C1)', '"C1": log_blend(vc, vp, W_C1)'),
    ("M07", "weights of BL25 and BL50 swapped", 'W_C1, W_BL25, W_BL50 = 0.75, 0.25, 0.5', 'W_C1, W_BL25, W_BL50 = 0.75, 0.5, 0.25'),
    ("M08", "A1 applied to positive envelopes", '    return ~np.isfinite(vp) & np.isfinite(ve) & (ve <= 0.0)', '    return ~np.isfinite(vp) & np.isfinite(ve)'),
    ("M09", "A1 not applied to an envelope of exactly 0", '    return ~np.isfinite(vp) & np.isfinite(ve) & (ve <= 0.0)', '    return ~np.isfinite(vp) & np.isfinite(ve) & (ve < 0.0)'),
    ("M10", "A1 puts 0 mL in the place of the envelope", '    return np.where(np.isfinite(vp), vp, np.where(a1_flag(vp, ve), ve, np.nan))', '    return np.where(np.isfinite(vp), vp, np.where(a1_flag(vp, ve), 0.0, np.nan))'),
    ("M11", "A1 applied to rows that have a plane volume", '    return np.where(np.isfinite(vp), vp, np.where(a1_flag(vp, ve), ve, np.nan))', '    return np.where(ve <= 0.0, ve, vp)'),
    ("M12", "A1 applied to rows that have a plane volume (flag)", '    return ~np.isfinite(vp) & np.isfinite(ve) & (ve <= 0.0)', '    return np.isfinite(ve) & (ve <= 0.0)'),
    ("M13", "A1 row accepted without v_stock equal to its reference volume", '    a1_ok = a1 & other & eq', '    a1_ok = a1 & other'),
    ("M14", "A1 row accepted without its status and inputs flags", '    a1_ok = a1 & other & eq', '    a1_ok = a1 & eq'),
    ("M15", "A1 reference is the carve volume on both gate paths", '    ref = np.where(path == "plane", ve, tv["v_carve"].to_numpy(float))', '    ref = tv["v_carve"].to_numpy(float)'),
    ("M16", "an empty plane volume with an envelope above 0 accepted on the collector's flag alone", '    ok = finite & path_ok & np.where(a1, a1_ok, plain_ok)', '    ok = path_ok & np.where(a1, a1_ok, tv["identity_pass"].astype(bool).to_numpy())'),
    ("M17", "relative identity tolerance loosened", 'ID_RTOL = 1e-6 ', 'ID_RTOL = 1e-3 '),
    ("M18", "published-statistics tolerance loosened", 'PUB_ATOL = 1e-9 ', 'PUB_ATOL = 1e-3 '),
    ("M19", "stop limit for left-out plates raised", 'LEFT_OUT_STOP = 0.02 ', 'LEFT_OUT_STOP = 0.05 '),
    ("M20", "stop limit made inclusive", '    stops = bool(share > LEFT_OUT_STOP + 0.0)', '    stops = bool(share >= LEFT_OUT_STOP)'),
    ("M21", "the stop rule does not fail the root", '"passed": bool((not stops) and p1["passed"] and p2["passed"] and p3["passed"])}', '"passed": bool(p1["passed"] and p2["passed"] and p3["passed"])}'),
    ("M22", "expectation (a) read at 2 percent", 'LEFT_OUT_EXPECT = 0.01 ', 'LEFT_OUT_EXPECT = 0.02 '),
    ("M23", "a failing kept item that is no row never leaves its plate out", '    for s, g in nonrow[nonrow["id_pass"].fillna(0) != 1].groupby("scene"):', '    for s, g in nonrow[nonrow["id_pass"].fillna(0) == 2].groupby("scene"):'),
    ("M24", "a found item with a failing chain row does not leave its plate out", '    for s, g in rows[found & ~ok_row].groupby("scene"):', '    for s, g in rows[found & ~ok_row & (rows["chain_row_missing"].to_numpy() == 1)].groupby("scene"):'),
    ("M25", "printed numbers compared one decimal too coarsely", '    return bool(np.isfinite(value) and abs(float(value) - float(printed)) <= 0.5 * 10.0 ** (-decimals) + 1e-9)',
     '    return bool(np.isfinite(value) and abs(float(value) - float(printed)) <= 0.5 * 10.0 ** (-decimals + 1) + 1e-9)'),
    ("M26", "identity point 3 reads the signed instead of the absolute plate error", '    a, b = pj["R0_ape"].reindex(ps.index).to_numpy(float), ps["tot_v_ape"].to_numpy(float)', '    a, b = pj["R0_signed"].reindex(ps.index).to_numpy(float), ps["tot_v_ape"].to_numpy(float)'),
    ("M27", "min instead of max in the score", '    return float(max(medians))', '    return float(min(medians))'),
    ("M28", "condition 1 accepts an upper end at 0", '    c1["pass"] = bool(c1["hi"] < 0)', '    c1["pass"] = bool(c1["hi"] <= 0)'),
    ("M29", "condition 1 reads the lower end of the interval", '    c1["pass"] = bool(c1["hi"] < 0)', '    c1["pass"] = bool(c1["lo"] < 0)'),
    ("M30", "limit of conditions 2, 3 and 5 loosened", 'COND_PP = 1.0 ', 'COND_PP = 2.0 '),
    ("M31", "limit of conditions 2, 3 and 5 made exclusive", '        d["pass"] = bool(d["diff"] <= COND_PP + TOL)', '        d["pass"] = bool(d["diff"] < COND_PP)'),
    ("M32", "condition 4 compares signed medians instead of absolute values", '"pass": bool(abs(x) <= abs(z) + TOL)', '"pass": bool(x <= z + TOL)'),
    ("M33", "condition 4 without the tolerance", '"pass": bool(abs(x) <= abs(z) + TOL)', '"pass": bool(abs(x) <= abs(z))'),
    ("M34", "limit of the large-item band moved", 'BIG_ML = SS.BIG_ML ', 'BIG_ML = 100.0 '),
    ("M35", "condition 3 satisfied by one root", '    c3["pass"] = all(c3[r]["pass"] for r in SEALED)', '    c3["pass"] = any(c3[r]["pass"] for r in SEALED)'),
    ("M36", "condition 4 satisfied by one root", '    c4["pass"] = all(c4[r]["pass"] for r in SEALED)', '    c4["pass"] = any(c4[r]["pass"] for r in SEALED)'),
    ("M37", "condition 5 reads the per-item validation median instead of the plate totals", '"val_plate": {a: core["val"]["plate"][a]["median_ape"] for a in (arm, "R0")}}', '"val_plate": {a: core["val"]["stats"][a]["median_ape"] for a in (arm, "R0")}}'),
    ("M38", "condition 2 reads a sealed-set root instead of the validation plates", '"val": {a: core["val"]["stats"][a]["median_ape"] for a in (arm, "R0")},', '"val": {a: core["roots"]["main"]["median_ape"][a] for a in (arm, "R0")},'),
    ("M39", "the signed median of the FIT items taken over all items (a missed item as -100)", 'r["median_signed"] = {a: float(np.median(SP.signed(o[m & found], vt[m & found]))) for a, o in outs.items()}',
     'r["median_signed"] = {a: float(np.median(SP.signed(o[m], vt[m]))) for a, o in outs.items()}'),
    ("M40", "wrong root for a sensor", 'SENSOR = {"val": "ip", "main": "ip", "v3b_nom": "v3b"}', 'SENSOR = {"val": "ip", "main": "v3b", "v3b_nom": "ip"}'),
    ("M41", "scene clusters where family clusters decide condition 1", '    d = core["score"]["diff"]["family"][f"{arm}-R0"]', '    d = core["score"]["diff"]["scene"][f"{arm}-R0"]'),
    ("M42", "seed range of the read-out shifted by one", 'SEEDS_100 = tuple(range(20270001, 20270101))', 'SEEDS_100 = tuple(range(20270000, 20270100))'),
    ("M43", "seed read-out ignores the seed of the replicate", '        draws = SS.Draws(fit[cluster].astype(str), B, s)', '        draws = SS.Draws(fit[cluster].astype(str), B, SEED_FAMILY)'),
    ("M44", "seed read-out clusters by scene whatever is asked", '        draws = SS.Draws(fit[cluster].astype(str), B, s)', '        draws = SS.Draws(fit["scene"].astype(str), B, s)'),
    ("M45", "family and scene seeds swapped", 'SEED_FAMILY, SEED_SCENE = SS.SEED_FAMILY, SS.SEED_SCENE', 'SEED_SCENE, SEED_FAMILY = SS.SEED_FAMILY, SS.SEED_SCENE'),
    ("M46", "seed of the per-plate intervals shifted (unpaired with the others)", '    draws = SS.Draws(scenes, B, SEED_SCENE)', '    draws = SS.Draws(scenes, B, SEED_SCENE + 1)'),
    ("M47", "per-plate totals over the rows of the found items only (non-row items dropped)", '    nr_mask = nonrow["scene"].astype(str).isin(set(scenes)).to_numpy() if len(nonrow) else np.zeros(0, bool)', '    nr_mask = np.zeros(len(nonrow), bool)'),
    ("M48", "the true volume of a missed item left out of the plate denominator", '    vt = np.concatenate([items["V_g"].to_numpy(float), np.zeros(len(scene_n))])', '    vt = np.concatenate([items["V_g"].to_numpy(float) * (items["found"].to_numpy(float) == 1), np.zeros(len(scene_n))])'),
    ("M49", "mean instead of median in the validation per-plate total", '"median_ape": float(np.median(pf[f"{a}_ape"])), "median_signed"', '"median_ape": float(np.mean(pf[f"{a}_ape"])), "median_signed"'),
    ("M50", "HOLD items kept in the FIT rows", '    fit_rows = rows[sealed & ~is_hold]', '    fit_rows = rows[sealed]'),
    ("M51", "a HOLD family among the validation items accepted", '    if (is_hold & (rows["root"] == "val").to_numpy()).any():', '    if False:'),
    ("M52", "the stored HOLD flag not checked against the HOLD list", '    if not np.array_equal(is_hold, rows["hold"].astype(int).to_numpy() == 1):', '    if False:'),
    ("M53", "the non-row items of the sealed plates kept after the load", '    return Chain(fit, val, non[non["root"] == "val"].reset_index(drop=True), hold, sealed_all, nonrow_sealed, summary)', '    return Chain(fit, val, non.reset_index(drop=True), hold, sealed_all, nonrow_sealed, summary)'),
    ("M54", "the plates left out stay in the tables", '    rows, non = rows[keep].reset_index(drop=True), non[keep_n].reset_index(drop=True)', '    rows, non = rows.reset_index(drop=True), non.reset_index(drop=True)'),
    ("M55", "a plate left out of one root left out of the others as well", '    left = {r: set(ident["left_out_scenes"].get(r, [])) for r in ROOTS}', '    left = {r: set().union(*[set(v) for v in ident["left_out_scenes"].values()]) for r in ROOTS}'),
    ("M56", "HOLD stage allowed to run twice", '    if (out / "hold2.json").exists() or list(out.glob("hold2_*.csv")):', '    if False:'),
    ("M57", "commit check of the decision record dropped", '    require_files(need, repo, allow_dirty, "the files of the decision record")', '    require_files(need, repo, True, "the files of the decision record")'),
    ("M58", "HOLD stage without a result block in the document", '    if f"<!-- block: {RESULT_BLOCK} -->" not in Path(doc).read_text():', '    if False:'),
    ("M59", "scoring allowed after the HOLD stage", '    if (out / "hold2.json").exists():\n        _fail("the HOLD stage has run: the scoring record is final")', '    if False:\n        _fail("the HOLD stage has run: the scoring record is final")'),
    ("M60", "identity gate not enforced", '    if not j.get("passed"):', '    if False:'),
    ("M61", "declaration not enforced", '    if not doc.exists() or not doc_prefix_ok(doc.read_bytes()):', '    if False:'),
    ("M62", "separator between the declaration and the amendment changed", 'DECL_BYTES, AMEND_BYTES, SEPARATOR = 11038, 1563, "\\n"', 'DECL_BYTES, AMEND_BYTES, SEPARATOR = 11038, 1563, "\\n\\n"'),
    ("M63", "declaration hash not checked", '    return bool(sha256_bytes(data[:n]) == DECL_SHA256 and', '    return bool(True and'),
    ("M64", "amendment hash not checked", 'and sha256_bytes(data[m:m + AMEND_BYTES]) == AMEND_SHA256)', 'and True)'),
    ("M65", "expectation (b) limit near the true masks loosened", 'EXP_B_NEAR = 1.5', 'EXP_B_NEAR = 3.0'),
    ("M66", "expectation (c) range of C1 moved", 'EXP_C = {"C1": (-3.5, -0.5), "C2": (-6.5, -2.5)}', 'EXP_C = {"C1": (-3.5, 0.5), "C2": (-6.5, -2.5)}'),
    ("M67", "expectation (c) without the interval condition", '        good = in_range(d["diff"], *EXP_C[a]) and excl', '        good = in_range(d["diff"], *EXP_C[a])'),
    ("M68", "expectation (d) without the comparison of the validation margin with C1's", '    d3 = bool(m2 < min(others) and m2 < r1["cond2"]["margin"])', '    d3 = bool(m2 < min(others))'),
    ("M69", "expectation (e) range of the FIT difference moved", 'EXP_E_FIT = (1.0, 3.5)', 'EXP_E_FIT = (0.0, 3.5)'),
    ("M70", "A1 read-out keeps the plate", '    wo = val[val["scene"] != A1_PLATE].reset_index(drop=True)', '    wo = val.reset_index(drop=True)'),
    ("M71", "cost of the masks with the sign flipped", '"diff_of_medians": float(np.median(e_c) - np.median(e_t))', '"diff_of_medians": float(np.median(e_t) - np.median(e_c))'),
    ("M72", "cost of the masks pairs items that have no stage-1 row", '    d = df[(df["found"] == 1) & (df["in_slim"] == 1)].reset_index(drop=True)', '    d = df[(df["found"] == 1)].reset_index(drop=True)'),
    ("M73", "median of the paired differences replaced by the difference of medians", '"median_of_paired_diffs": float(np.median(e_c - e_t))', '"median_of_paired_diffs": float(np.median(e_c) - np.median(e_t))'),
    ("M74", "expectation (b) over found items only", '        x = df[(df["root"] == root) & (df["in_slim"] == 1)].reset_index(drop=True)\n        ch = item_arms(x)', '        x = df[(df["root"] == root) & (df["in_slim"] == 1) & (df["found"] == 1)].reset_index(drop=True)\n        ch = item_arms(x)'),
    ("M75", "the gate path of a missed item left empty", '    rows["gate_path"] = rows["scene"].map(path.map(lambda x: x[0])).fillna("none")', '    rows["gate_path"] = np.where(found, rows["scene"].map(path.map(lambda x: x[0])), "none")'),
    ("M76", "a found item matched to the chain item of any plate", '    rows = rows.merge(key, on=["scene", "row_item_key"], how="left")', '    rows = rows.merge(key.drop(columns="scene"), on=["row_item_key"], how="left")'),
    ("M77", "extras volume share without the extras in the denominator", '"extra_vol_share_pooled_pct": 100.0 * float(ex.sum() / tot.sum()) if tot.sum() > 0 else float("nan")', '"extra_vol_share_pooled_pct": 100.0 * float(ex.sum() / (tot - ex).sum()) if tot.sum() > 0 else float("nan")'),
    ("M78", "extras share averaged over plates whose volume is not positive too", '        pos = tot > 0\n', '        pos = tot > -1e18\n'),
    ("M79", "the signed median of a set taken over all items", '    s = SP.signed(v[found], vt[found])\n    return {"n": int(len(e)), "n_found"', '    s = SP.signed(v, vt)\n    return {"n": int(len(e)), "n_found"'),
    ("M80", "missed items left out of the median APE", '    e = SP.ape(v, vt)\n    s = SP.signed(v[found], vt[found])', '    e = SP.ape(v[found], vt[found])\n    s = SP.signed(v[found], vt[found])'),
]


def run_tests(module_file: Path | None, k: str = "test_unit_") -> tuple[int, str]:
    """pytest on the unit tests; `module_file` (a changed copy of the module) is loaded through FULLPLATES_CHAIN_FILE.  The copy sits in a scratch tree `pipeline/eval/` with the folders `results` and `docs`
    linked to those of the repository, so that its REPO constant resolves as it does for the real module."""
    env = dict(os.environ)
    env.pop("FULLPLATES_CHAIN_FILE", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"                                  # a changed copy of the same size written within the same second would otherwise be served from the previous copy's bytecode
    if module_file is not None:
        env["FULLPLATES_CHAIN_FILE"] = str(module_file)
        shutil.rmtree(Path(module_file).parent / "__pycache__", ignore_errors=True)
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
    ap.add_argument("--out", type=Path, default=REPO / "results/fullplates/stage2/mutants_chain.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    src = MODULE.read_text()
    want = {x for x in a.only.split(",") if x}
    ids = [m[0] for m in MUTANTS]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate mutant ids")
    if a.check:
        bad = [(m[0], src.count(m[2])) for m in MUTANTS if src.count(m[2]) != 1]
        print("mutants:", len(MUTANTS), "; texts that do not occur exactly once:", bad)
        sys.exit(1 if bad else 0)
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
            f = Path(td) / "pipeline/eval/fullplates_chain.py"
            f.parent.mkdir(parents=True, exist_ok=True)
            for d in ("results", "docs"):
                if not (Path(td) / d).exists():
                    (Path(td) / d).symlink_to(REPO / d)
            f.write_text(src.replace(old, new))
            t1 = time.time()
            rc, txt = run_tests(f)
            rows.append({"id": mid, "what": what, "old": old.strip(), "new": new.strip()[:300], "killed": rc != 0, "killed_by": failing_test(txt), "seconds": round(time.time() - t1, 1)})
            print(mid, "KILLED by " + rows[-1]["killed_by"] if rc != 0 else "SURVIVED", flush=True)
    rec = {"module_sha256": hashlib.sha256(MODULE.read_bytes()).hexdigest(), "module": "pipeline/eval/fullplates_chain.py", "tests": "pipeline/tests/test_fullplates_chain.py", "selection": "-k test_unit_ (hand-made numbers only)",
           "unit_tests_passing_on_the_unchanged_module": n_unit, "mutants": len(rows), "killed": int(sum(r["killed"] for r in rows)), "survived": [r["id"] for r in rows if not r["killed"]], "rows": rows,
           "seconds": round(time.time() - t0, 1)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rec, indent=1))
    print(f"{rec['killed']} of {rec['mutants']} mutants killed; survived: {rec['survived']}")


if __name__ == "__main__":
    main(sys.argv[1:])
