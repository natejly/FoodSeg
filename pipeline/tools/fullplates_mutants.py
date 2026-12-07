"""Mutation check of eval.fullplates_blend (docs/FULL_PLATES.md, stage 1).

    python -m tools.fullplates_mutants [--out ../results/fullplates/stage1/mutants.json] [--only M01,M07]

Every mutant is one hand-made change of the module's source (an exact text is replaced, once); the unit tests of tests/test_fullplates_blend.py (`-k test_unit_`, hand-made numbers only) are run
against the changed copy, which the test file loads through the environment variable FULLPLATES_BLEND_FILE.  A mutant is KILLED when the tests fail, SURVIVED when they pass.  The unchanged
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
MODULE = REPO / "pipeline/eval/fullplates_blend.py"
TESTS = REPO / "pipeline/tests/test_fullplates_blend.py"

_UNPAIRED = ('        res["diff"][cluster] = {f"{a}-{b}": {"diff": tb.score(a) - tb.score(b), '
             '"lo": SS.interval(tb.score_rep(a) - SS.TableBoot(fit, outs, SS.Draws(fit[cluster].astype(str), B, seed + 1), cluster, SCORE_TABLES, policies=list(outs)).score_rep(b))[0], '
             '"hi": SS.interval(tb.score_rep(a) - SS.TableBoot(fit, outs, SS.Draws(fit[cluster].astype(str), B, seed + 1), cluster, SCORE_TABLES, policies=list(outs)).score_rep(b))[1]} '
             'for a, b in pairs if a in outs and b in outs}')

MUTANTS = [
    ("M01", "wrong weight on the plane volume in C1", 'W_C1, W_BL25, W_BL50 = 0.75, 0.25, 0.5', 'W_C1, W_BL25, W_BL50 = 0.5, 0.25, 0.5'),
    ("M02", "weights of BL25 and BL50 swapped", 'W_C1, W_BL25, W_BL50 = 0.75, 0.25, 0.5', 'W_C1, W_BL25, W_BL50 = 0.75, 0.5, 0.25'),
    ("M03", "plane and carve volumes swapped in C1", '"C1": log_blend(vp, vc, W_C1)', '"C1": log_blend(vc, vp, W_C1)'),
    ("M04", "R0 floored at 1 mL (the declaration scores R0 unfloored)", 'out = {"R0": vs, "CV": vc', 'out = {"R0": SP.floor(vs), "CV": vc'),
    ("M05", "CV and C2 swapped", '"CV": vc, "C2": vp, "C1"', '"CV": vp, "C2": vc, "C1"'),
    ("M06", "non-finite volume accepted", 'if not np.isfinite(x).all():\n            raise ValueError(f"non-finite {name}: the arms impute nothing")',
     'if False:\n            raise ValueError(f"non-finite {name}: the arms impute nothing")'),
    ("M07", "band edge moved to the lower band", '    return SS.band_index(vt)\n', '    return np.searchsorted(np.asarray(SS.BAND_EDGES, float), np.asarray(vt, float), side="left")\n'),
    ("M08", "limit of the large-item band moved", 'BIG_ML = SS.BIG_ML', 'BIG_ML = 100.0'),
    ("M09", "HOLD items not excluded from the rows of the decision", '    return df[~is_hold].reset_index(drop=True), df[is_hold].reset_index(drop=True)', '    return df.reset_index(drop=True), df[is_hold].reset_index(drop=True)'),
    ("M10", "HOLD families matched by lower-case name", '    is_hold = df["family"].astype(str).isin(names).to_numpy()', '    is_hold = df["family"].astype(str).str.lower().isin({n.lower() for n in names}).to_numpy()'),
    ("M11", "min instead of max in the score", '    return float(max(table_medians))', '    return float(min(table_medians))'),
    ("M12", "wrong tables in the score (T0 instead of the lidar T2 table)", 'SCORE_TABLES = SS.SCORE_TABLES', 'SCORE_TABLES = (("T2", "ip"), ("T0", "ip"))'),
    ("M13", "wrong sensor in the score (iphone_v2 read twice)", 'SCORE_TABLES = SS.SCORE_TABLES', 'SCORE_TABLES = (("T2", "ip"), ("T2", "ip"))'),
    ("M14", "unpaired draws: the second arm of a score difference gets its own seed", '        res["diff"][cluster] = {f"{a}-{b}": tb.score_diff(a, b) for a, b in pairs if a in outs and b in outs}', _UNPAIRED),
    ("M15", "abs dropped in the per-plate total", '    g["ape"] = 100.0 * np.abs(ratio)', '    g["ape"] = 100.0 * ratio'),
    ("M16", "mean instead of sum of the true volumes in the per-plate total", 'vt_sum=("vt", "sum")', 'vt_sum=("vt", "mean")'),
    ("M17", "floor dropped in the repeat-capture metric", '    L = np.log(SP.floor(np.asarray(vols, float)))', '    L = np.log(np.asarray(vols, float))'),
    ("M18", "repeat-capture metric: spread to the median instead of the largest log-ratio", '    return L.max(axis=1) - L.min(axis=1)', '    return L.max(axis=1) - np.median(L, axis=1)'),
    ("M19", "equivalent thickness without the factor 10", '    return 10.0 * (np.asarray(v, float) - np.asarray(vt, float)) / np.asarray(area_cm2, float)',
     '    return (np.asarray(v, float) - np.asarray(vt, float)) / np.asarray(area_cm2, float)'),
    ("M20", "equivalent thickness with the sign flipped", '    return 10.0 * (np.asarray(v, float) - np.asarray(vt, float)) / np.asarray(area_cm2, float)',
     '    return 10.0 * (np.asarray(vt, float) - np.asarray(v, float)) / np.asarray(area_cm2, float)'),
    ("M21", "share of items with APE up to 10 percent made exclusive", '"share_ape_le_10": float(np.mean(e <= 10.0))', '"share_ape_le_10": float(np.mean(e < 10.0))'),
    ("M22", "p90 replaced by the median", 'np.percentile(e, 90)', 'np.percentile(e, 50)'),
    ("M23", "G4 limit loosened", 'G4_PP = 1.0 ', 'G4_PP = 2.0 '),
    ("M24", "condition 3 limit loosened", 'COND3_PP = 1.0 ', 'COND3_PP = 3.0 '),
    ("M25", "G4 limit made exclusive", '    q1["pass"] = bool(q1["diff"] <= G4_PP + TOL)', '    q1["pass"] = bool(q1["diff"] < G4_PP)'),
    ("M26", "condition 1 accepts an upper end at 0", '    c1["pass"] = bool(c1["hi"] < 0)', '    c1["pass"] = bool(c1["hi"] <= 0)'),
    ("M27", "condition 1 reads the lower end of the interval", '    c1["pass"] = bool(c1["hi"] < 0)', '    c1["pass"] = bool(c1["lo"] < 0)'),
    ("M28", "condition 4 compares signed medians instead of absolute values", '        c4[sen]["pass"] = bool(c4[sen]["abs_c1"] <= c4[sen]["abs_r0"] + TOL)',
     '        c4[sen]["pass"] = bool(c4[sen]["signed_c1"] <= c4[sen]["signed_r0"] + TOL)'),
    ("M29", "absolute bound next to condition 4 always reported as holding", '        c4[sen]["abs_bound_c1_pass"] = bool(c4[sen]["abs_c1"] <= ABS_BOUND_PCT + TOL)', '        c4[sen]["abs_bound_c1_pass"] = True'),
    ("M30", "items of 80 mL and above and the signed medians taken from the T0 rows", '        m = SS.table_mask(fit, "T2", sen)\n        t2n[sen]', '        m = SS.table_mask(fit, "T0", sen)\n        t2n[sen]'),
    ("M31", "seed range of the read-out shifted by one", 'SEEDS_100 = tuple(range(20270001, 20270101))', 'SEEDS_100 = tuple(range(20270000, 20270100))'),
    ("M32", "identity gate not enforced", '    if not j.get("all_equal"):', '    if False:'),
    ("M33", "commit check of the HOLD stage dropped", '    bad = [] if allow_dirty else uncommitted(need, repo)', '    bad = []'),
    ("M34", "HOLD stage allowed to run twice", '    if (out / "hold.json").exists() or list(out.glob("hold_*.csv")):', '    if False:'),
    ("M35", "HOLD stage without a decision record in the document", '    if "## 3. Decision record" not in Path(doc).read_text():', '    if False:'),
    ("M36", "ratio limit of the Q4 reading loosened", 'H_RATIO_MAX = 1.5', 'H_RATIO_MAX = 3.0'),
    ("M37", "flat reading without the ratio", '    flat = bool(positive and ratio <= H_RATIO_MAX + TOL)', '    flat = bool(positive)'),
    ("M38", "a plate with items on both gate paths accepted", '    if (path["min"] != path["max"]).any():', '    if False:'),
    ("M39", "scene seed of the per-plate intervals shifted", '    draws = SS.Draws(scenes, B, SEED_SCENE)', '    draws = SS.Draws(scenes, B, SEED_SCENE + 1)'),
    ("M40", "scene and family seeds swapped in the interval tables", '    st = stats_table(df, outs, arms, by)\n    for cluster, seed in (("scene", SEED_SCENE), ("family", SEED_FAMILY)):',
     '    st = stats_table(df, outs, arms, by)\n    for cluster, seed in (("scene", SEED_FAMILY), ("family", SEED_SCENE)):'),
    ("M41", "seed read-out ignores the seed of the replicate", '        draws = SS.Draws(fit[cluster].astype(str), B, s)', '        draws = SS.Draws(fit[cluster].astype(str), B, SEED_FAMILY)'),
    ("M42", "true-volume check of the repeat captures dropped", '    if float((vt["max"] - vt["min"]).max()) > 1e-6:', '    if False:'),
    ("M43", "set D items matched to the sealed set by name instead of by family unit", '        shared = x["family"].astype(str).isin(a_units)', '        shared = x["name"].astype(str).isin(a_units)'),
    ("M44", "the HOLD-family item of set D counted among the items of the tables", '"in_tables": int((~hold).sum())', '"in_tables": int(len(x))'),
    ("M45", "addendum allowed to run twice", '    if (out / "ADDENDUM.md").exists() or (out / "addendum_D.json").exists():', '    if False:'),
    ("M46", "addendum allowed before the decision record and the HOLD stage", '    missing = [f for f in ("decision.json", "hold.json", "core.json") if not (out / f).exists()]', '    missing = []'),
]


def run_tests(module_file: Path | None, k: str = "test_unit_") -> tuple[int, str]:
    """pytest on the unit tests; `module_file` (a changed copy of the module) is loaded through FULLPLATES_BLEND_FILE.  The copy sits in a scratch tree `pipeline/eval/` with the folders `results` and `docs`
    linked to those of the repository, so that its REPO constant resolves as it does for the real module."""
    env = dict(os.environ)
    env.pop("FULLPLATES_BLEND_FILE", None)
    if module_file is not None:
        env["FULLPLATES_BLEND_FILE"] = str(module_file)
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
    ap.add_argument("--out", type=Path, default=REPO / "results/fullplates/stage1/mutants.json")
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
            f = Path(td) / "pipeline/eval/fullplates_blend.py"
            f.parent.mkdir(parents=True, exist_ok=True)
            for d in ("results", "docs"):
                if not (Path(td) / d).exists():
                    (Path(td) / d).symlink_to(REPO / d)
            f.write_text(src.replace(old, new))
            t1 = time.time()
            rc, txt = run_tests(f)
            rows.append({"id": mid, "what": what, "old": old.strip(), "new": new.strip()[:300], "killed": rc != 0, "killed_by": failing_test(txt), "seconds": round(time.time() - t1, 1)})
            print(mid, "KILLED by " + rows[-1]["killed_by"] if rc != 0 else "SURVIVED", flush=True)
    rec = {"module_sha256": hashlib.sha256(MODULE.read_bytes()).hexdigest(), "module": "pipeline/eval/fullplates_blend.py", "tests": "pipeline/tests/test_fullplates_blend.py", "selection": "-k test_unit_ (hand-made numbers only)", "unit_tests_passing_on_the_unchanged_module": n_unit,
           "mutants": len(rows), "killed": int(sum(r["killed"] for r in rows)), "survived": [r["id"] for r in rows if not r["killed"]], "rows": rows, "seconds": round(time.time() - t0, 1)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rec, indent=1))
    print(f"{rec['killed']} of {rec['mutants']} mutants killed; survived: {rec['survived']}")


if __name__ == "__main__":
    main(sys.argv[1:])
