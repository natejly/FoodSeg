"""Tests of the confirmation on block B (docs/S3D_FIT_METHODS.md section 8, track MAIN/s3dfit, stage 1f): the rules of section 3.7 as code flip exactly at their boundaries, the freeze's tables give the decisions of
section 5.7, every deciding quantity is a cell of the table it comes from, the committed confirmation files are reproduced from the committed rows and tables, the independent code reproduces the tables of block B, and
the numbers of section 8 are the cells of the files they name (and fail the check when one is changed)."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))

from tools import s3dfit_confirm as C  # noqa: E402

CLU = ROOT / "results/s3dfit/synth_cluster"
DOC = ROOT / "docs/S3D_FIT_METHODS.md"
HAVE = (CLU / "confirm/confirm_table8.csv").exists() and (CLU / "rows_B.csv.gz").exists() and (ROOT / "results/s3dfit/synth/rows_A.csv.gz").exists()
committed = pytest.mark.skipif(not HAVE, reason="the committed rows and tables of the confirmation are not in this tree")

# ---------------------------------------------------------------------------------------------- synthetic tables
BASE = dict(
    pose={("R3f - R1", 1.0): (0.7, 0.3, 1.2), ("R3f - R1", 3.0): (0.4, 0.0, 0.9), ("R2s - R2", 1.0): (0.1, -0.1, 0.5), ("R2s - R2", 3.0): (-0.4, -0.6, -0.3), ("R2 - R1", 0.0): (0.08, 0.03, 0.27)},
    tilt={("R3 - R1", "t5"): (5.0, 3.0, 7.0), ("R3 - R1", "t15"): (20.0, 15.0, 23.0)},
    e0={("R3f - R1", "e0"): (-0.9, -1.5, -0.5)},
    best=(3.0, 0.15), sil=(0.10, 0.95),
    fb={"R1": (7.0, 14.0, 39.0), "R2": (8.0, 15.0, 38.0), "R3f": (8.0, 17.0, 33.0), "R2s": (7.0, 15.0, 28.0)},
)


def write_tables(folder: Path, **over) -> Path:
    """The six tables that the rules read, with the values of BASE (the freeze's decisions); an override of a dict (pose, tilt, e0, fb) is merged entry by entry into BASE's, any other one replaces the value."""
    p = {k: (dict(v) if isinstance(v, dict) else v) for k, v in BASE.items()}
    for k, v in over.items():
        if isinstance(p[k], dict):
            p[k].update(v)
        else:
            p[k] = v
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([dict(pair=a, pose_px=b, n_scenes=70, n_cells=4, median_diff=m, lo=lo, hi=hi) for (a, b), (m, lo, hi) in p["pose"].items()]).to_csv(folder / "paired_pose_mesh.csv", index=False)
    pd.DataFrame([dict(pair=a, start_kind=b, n_scenes=70, n_cells=4, median_diff=m, lo=lo, hi=hi) for (a, b), (m, lo, hi) in p["tilt"].items()]).to_csv(folder / "paired_tilt_mesh.csv", index=False)
    pd.DataFrame([dict(pair=a, start_kind=b, n_scenes=70, n_cells=2, median_diff=m, lo=lo, hi=hi) for (a, b), (m, lo, hi) in p["e0"].items()]).to_csv(folder / "paired_e0start_mesh.csv", index=False)
    pd.DataFrame([dict(max_res_mm=p["best"][0], max_out=p["best"][1])]).to_csv(folder / "dnh_rule_best.csv")
    pd.DataFrame([dict(rule="two conditions", t_sil=np.nan, delta_youden_test=0.0), dict(rule=f"plus S_sil < {p['sil'][1]}", t_sil=p["sil"][1], delta_youden_test=p["sil"][0])]).to_csv(folder / "dnh_rule_sil.csv", index=False)
    pd.DataFrame([dict(fit=f, n_flagged_with_e0i=200, fit_abs_mesh=a, e0i_abs_mesh=b, e0i_better_mesh_pct=c) for f, (a, b, c) in p["fb"].items()]).to_csv(folder / "dnh_fallback.csv", index=False)
    return folder


def gives(folder: Path) -> dict[int, str]:
    return {d["id"]: d["gives"] for d in C.decisions(C.tables(folder))}


def test_the_baseline_tables_give_the_decisions_of_the_freeze(tmp_path):
    g = gives(write_tables(tmp_path / "t"))
    assert g == {1: "R7 = R1 (term removed)", 2: "R8 = R2 (term removed)", 3: "R7 and R8 both frozen", 4: "R3 leaves", 5: "guard stays", 6: "3.0 mm and 0.15", 7: "S_sil enters, T_S 0.95", 8: "fallback none"}


def test_each_rule_flips_exactly_at_its_boundary(tmp_path):
    n = iter(range(100))

    def g(**over):
        return gives(write_tables(tmp_path / f"t{next(n)}", **over))
    # 1 and 2 (3.7 item 1): the term survives iff the median is at most 0 at 1 px AND at 3 px; a positive median at either level removes it, whatever the interval
    kept = {("R3f - R1", 1.0): (0.0, -1.0, 1.0), ("R3f - R1", 3.0): (-0.2, -1.0, 1.0)}
    assert g(pose=kept)[1] == "R7 = R3f (term kept)"
    assert g(pose={**kept, ("R3f - R1", 1.0): (1e-9, -1.0, 1.0)})[1] == "R7 = R1 (term removed)"
    assert g(pose={**kept, ("R3f - R1", 3.0): (1e-9, -1.0, 1.0)})[1] == "R7 = R1 (term removed)"
    kept8 = {("R2s - R2", 1.0): (-0.1, -1.0, 1.0), ("R2s - R2", 3.0): (0.0, -1.0, 1.0)}
    assert g(pose=kept8)[2] == "R8 = R2s (term kept)"
    assert g(pose={("R2s - R2", 1.0): (-0.1, -1.0, 1.0), ("R2s - R2", 3.0): (1e-9, -1.0, 1.0)})[2] == "R8 = R2 (term removed)"
    assert g(pose=kept)[2] == "R8 = R2 (term removed)", "the two terms are decided separately"
    # 4 (3.7 item 3): R3 leaves iff its median is positive at t5 or at t15
    assert g(tilt={("R3 - R1", "t5"): (0.0, -1, 1), ("R3 - R1", "t15"): (-3.0, -4, -1)})[4] == "R3 stays"
    assert g(tilt={("R3 - R1", "t5"): (0.0, -1, 1), ("R3 - R1", "t15"): (1e-9, -4, -1)})[4] == "R3 leaves"
    assert g(tilt={("R3 - R1", "t5"): (1e-9, -1, 1), ("R3 - R1", "t15"): (-3.0, -4, -1)})[4] == "R3 leaves"
    # 5 (3.7 item 4): the guard stays iff R3f - R1 at e0 is at most 1 percentage point
    assert g(e0={("R3f - R1", "e0"): (1.0, 0.0, 2.0)})[5] == "guard stays"
    assert g(e0={("R3f - R1", "e0"): (1.0 + 1e-9, 0.0, 2.0)})[5] == "guard named for e0 starts"
    # 6: the pair of dnh_rule_best is copied
    assert g(best=(4.0, 0.10))[6] == "4.0 mm and 0.10"
    # 7 (3.7 item 5): S_sil enters iff the gain on the test half is at least 0.05
    assert g(sil=(0.05, 0.9))[7] == "S_sil enters, T_S 0.90"
    assert g(sil=(0.05 - 1e-9, 0.9))[7] == "S_sil does not enter"
    # 8 (3.7 item 6): E0i is named iff its median error is smaller than the fit's AND it is closer on at least half of the rows
    assert g(fb={"R2": (8.0, 7.0, 50.0)})[8] == "fallback e0i for R2"
    assert g(fb={"R2": (8.0, 7.0, 49.999)})[8] == "fallback none"
    assert g(fb={"R2": (8.0, 9.0, 80.0)})[8] == "fallback none", "closer on most rows but a larger median: not named"
    assert g(fb={"R2": (8.0, 8.0, 80.0)})[8] == "fallback none", "equal medians: not smaller"
    assert g(fb={"R1": (8.0, 7.0, 60.0), "R3f": (8.0, 7.0, 51.0)})[8] == "fallback e0i for R1, R3f"


def test_the_verdict_names_the_decision_that_differs_and_only_that_one(tmp_path):
    ref = write_tables(tmp_path / "ref")
    other = write_tables(tmp_path / "other", pose={("R2s - R2", 1.0): (-0.3, -0.6, 0.1)}, best=(3.5, 0.15))
    t8 = C.table8({"freeze": ("freeze", ref, None, "A"), "B": ("B", other, None, "B"), "AB": ("AB", ref, None, "AB")})
    d = t8[t8.data == "B"].set_index("decision")["same"]
    assert d.to_dict() == {1: "same", 2: "DIFFERENT", 3: "same", 4: "same", 5: "same", 6: "DIFFERENT", 7: "same", 8: "same"}
    assert set(t8[t8.data == "AB"].same) == {"same"} and set(t8[t8.data == "freeze"].same) == {"reference"}
    assert t8[(t8.data == "B") & (t8.decision == 2)].gives.iloc[0] == "R8 = R2s (term kept)" and t8[(t8.data == "B") & (t8.decision == 6)].gives.iloc[0] == "3.5 mm and 0.15"


def test_decision_3_is_the_same_whatever_the_numbers_are(tmp_path):
    ref = write_tables(tmp_path / "ref")
    other = write_tables(tmp_path / "other", pose={("R2 - R1", 0.0): (-5.0, -6.0, -4.0)})
    t8 = C.table8({"freeze": ("freeze", ref, None, "A"), "B": ("B", other, None, "B")})
    assert t8[(t8.data == "B") & (t8.decision == 3)].same.iloc[0] == "same" and t8[(t8.data == "B") & (t8.decision == 3)].q1.iloc[0] == -5.0


# ---------------------------------------------------------------------------------------------- the committed files
@committed
def test_the_decisions_of_the_freeze_tables_are_the_list_of_section_5_7(monkeypatch):
    monkeypatch.chdir(ROOT)
    assert gives(C.SYN / "tables_A") == {1: "R7 = R1 (term removed)", 2: "R8 = R2 (term removed)", 3: "R7 and R8 both frozen", 4: "R3 leaves", 5: "guard stays", 6: "3.0 mm and 0.15", 7: "S_sil enters, T_S 0.95", 8: "fallback none"}
    assert (C.FROZEN["max_res_mm"], C.FROZEN["max_out"], C.FROZEN["min_s_sil"]) == (3.0, 0.15, 0.95)
    from eval import s3dfit_fit as FIT
    assert (FIT.DNH_MAX_RES_MM, FIT.DNH_MAX_OUT, FIT.DNH_MIN_S_SIL) == (C.FROZEN["max_res_mm"], C.FROZEN["max_out"], C.FROZEN["min_s_sil"])


@committed
def test_every_quantity_of_the_table_is_the_cell_of_the_table_it_comes_from(monkeypatch):
    monkeypatch.chdir(ROOT)
    t8 = pd.read_csv(CLU / "confirm/confirm_table8.csv")
    assert len(t8) == 40 and set(t8.data) == set(C.DATA) and set(t8.decision) == set(range(1, 9))
    for k, (_, tdir, _, _) in C.DATA.items():
        pp, pt, pe = (pd.read_csv(tdir / f"{n}.csv") for n in ("paired_pose_mesh", "paired_tilt_mesh", "paired_e0start_mesh"))
        best, sil, fb = pd.read_csv(tdir / "dnh_rule_best.csv"), pd.read_csv(tdir / "dnh_rule_sil.csv"), pd.read_csv(tdir / "dnh_fallback.csv")
        r = t8[t8.data == k].set_index("decision")

        def trio(t, **kv):
            m = np.ones(len(t), dtype=bool)
            for c, v in kv.items():
                m &= np.asarray(np.isclose(t[c].astype(float), v) if isinstance(v, float) else (t[c] == v))
            assert m.sum() == 1, kv
            x = t[m].iloc[0]
            return [x.median_diff, x.lo, x.hi]
        want = {1: trio(pp, pair="R3f - R1", pose_px=1.0) + trio(pp, pair="R3f - R1", pose_px=3.0), 2: trio(pp, pair="R2s - R2", pose_px=1.0) + trio(pp, pair="R2s - R2", pose_px=3.0),
                3: trio(pp, pair="R2 - R1", pose_px=0.0) + [np.nan] * 3, 4: trio(pt, pair="R3 - R1", start_kind="t5") + trio(pt, pair="R3 - R1", start_kind="t15"), 5: trio(pe, pair="R3f - R1", start_kind="e0") + [np.nan] * 3,
                6: [best.max_res_mm[0], np.nan, np.nan, best.max_out[0], np.nan, np.nan]}
        for i, w in want.items():
            got = r.loc[i, ["q1", "q1_lo", "q1_hi", "q2", "q2_lo", "q2_hi"]].to_numpy(float)
            assert np.allclose(got, np.array(w, float), rtol=0, atol=1e-12, equal_nan=True), (k, i)
        p = sil[sil.rule.str.startswith("plus")].iloc[0]
        assert np.isclose(r.loc[7, "q1"], p.delta_youden_test, atol=1e-12) and np.isclose(r.loc[7, "q2"], p.t_sil)
        assert np.isclose(r.loc[8, "q1"], fb.e0i_better_mesh_pct.max(), atol=1e-12) and r.loc[8, "q2"] == int((fb.e0i_abs_mesh < fb.fit_abs_mesh).sum())


@committed
def test_the_committed_confirmation_files_are_reproduced_from_the_committed_rows_and_tables(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    assert C.main(["--out", str(tmp_path / "confirm"), "--parts", str(tmp_path / "no_parts")]) == 0
    for name in ("confirm_table8.csv", "confirm_dnh_frozen.csv", "confirm_counts.csv", "confirm_fallback.csv"):
        pd.testing.assert_frame_equal(pd.read_csv(tmp_path / "confirm" / name), pd.read_csv(CLU / "confirm" / name), check_exact=False, rtol=1e-12, atol=1e-12)
    for name in ("confirm_table8.md", "confirm_dnh_frozen_pooled.md", "confirm_dnh_frozen_r1r2.md", "confirm_fallback.md", "confirm_quotes_B.md"):
        assert (tmp_path / "confirm" / name).read_text() == (CLU / "confirm" / name).read_text(), name
    t8 = pd.read_csv(CLU / "confirm/confirm_table8.csv")
    assert (t8.same == "DIFFERENT").sum() == 0 and (t8.same == "same").sum() == 32 and (t8.same == "reference").sum() == 8


@committed
def test_the_frozen_rule_on_the_freeze_rows_is_the_test_half_of_the_modules_table():
    fr = pd.read_csv(CLU / "confirm/confirm_dnh_frozen.csv")
    row = fr[(fr.data == "freeze") & (fr.scope == "test half") & (fr.fit == "R1+R2+R3f+R2s")].iloc[0]
    s = pd.read_csv(ROOT / "results/s3dfit/synth/tables_A/dnh_rule_sil.csv")
    two, three = s[s.rule == "two conditions"].iloc[0], s[s.rule.str.startswith("plus")].iloc[0]
    assert np.allclose([row.tpr2, row.fpr2, row.tpr3, row.fpr3], [two.tpr_test, two.fpr_test, three.tpr_test, three.fpr_test], rtol=0, atol=1e-12)
    # the frozen rule fires on the same rows as the library's do_no_harm (the three thresholds, the failed flag aside)
    from eval import s3dfit_fit as FIT
    assert FIT.do_no_harm(3.0 + 1e-9, 0.0, s_sil=1.0) and not FIT.do_no_harm(3.0, 0.15, s_sil=0.95) and FIT.do_no_harm(0.0, 0.0, s_sil=0.95 - 1e-9) and FIT.do_no_harm(0.0, 0.15 + 1e-9, s_sil=1.0)


@committed
def test_the_independent_code_reproduces_the_tables_of_block_b_and_fails_on_a_wrong_one(tmp_path):
    from tools import s3dfit_freeze_verify as V
    tb = CLU / "tables_B"
    common = ["--rows", str(CLU / "rows_B.csv.gz"), "--block", "B", "--tables-only"]
    assert V.main(common + ["--tables", str(tb), "--out", str(tmp_path / "ok")]) == 0
    res = json.loads((tmp_path / "ok/freeze_verify.json").read_text())
    assert res["ok"] and res["n_failed"] == 0 and res["n_checks"] > 200 and res["max_abs_diff"] <= 1e-9 and res["block"] == "B"
    d = res["decisions"]
    assert (d["max_res_mm"], d["max_out"], d["t_sil"], d["s_sil_enters"]) == (3.0, 0.15, 0.95, True) and d["fallback_e0i_named_for"] == []
    bad = tmp_path / "tables_bad"
    shutil.copytree(tb, bad)
    t = pd.read_csv(bad / "paired_pose_mesh.csv")
    t.loc[(t["pair"] == "R2s - R2") & (t["pose_px"] == 1.0), "median_diff"] = -0.2                  # the median that decides R8 at 1 px, flipped
    t.to_csv(bad / "paired_pose_mesh.csv", index=False)
    assert V.main(common + ["--tables", str(bad), "--out", str(tmp_path / "bad")]) == 1
    # the committed verification files agree with a fresh run on the freeze's own rows (block A: the options change nothing there)
    for v in ("A_cl", "B", "AB", "AB_cl"):
        r = json.loads((ROOT / f"results/s3dfit/checks/confirm_verify/{v}/freeze_verify.json").read_text())
        assert r["ok"] and r["n_failed"] == 0 and r["max_abs_diff"] <= 1e-9


@committed
def test_section_8_tables_are_the_generated_ones_and_its_numbers_are_the_cells_of_the_files_it_names(tmp_path):
    from tools import s3dfit_numcheck as N
    doc = DOC.read_text()
    i = doc.index("## 8. Confirmation on block B")
    for name in ("confirm_table8.md", "confirm_dnh_frozen_pooled.md", "confirm_dnh_frozen_r1r2.md", "confirm_fallback.md"):
        assert (CLU / "confirm" / name).read_text().strip() in doc[i:], name
    for part in (CLU / "confirm/confirm_quotes_B.md").read_text().strip().split("\n\n"):
        assert part.strip() in doc[i:]
    args = ["--doc", str(DOC), "--root", str(ROOT), "--base", str(ROOT / "results/s3dfit"), "--from", "^## 8", "--to", "^## 9", "--claims", str(ROOT / "results/s3dfit/checks/numcheck_claims_B.json"), "--allow", "0.05"]
    rc = N.main(args + ["--out", str(tmp_path / "res.json")])
    res = json.loads((tmp_path / "res.json").read_text())
    assert rc == 0 and res["ok"] and res["not_found_count"] == 0 and not res["unresolved_files"] and not res["units_without_source"]
    assert res["integer_claims"]["failed"] == [] and res["integer_claims"]["verified"] == res["integer_claims"]["checked"] >= 25
    assert res["triples"]["found"] == res["triples"]["checked"] >= 40 and res["table_rows"]["found_as_one_row"] == res["table_rows"]["checked"] >= 90
    # one changed number in a sentence (an interval end) and one in a table row make the check fail
    assert "+0.491 [0.256, 0.772]" in doc[i:]
    bad = tmp_path / "doc_bad.md"
    bad.write_text(doc[:i] + doc[i:].replace("+0.491 [0.256, 0.772]", "+0.491 [0.256, 0.782]", 1).replace("| 6 | B alone | 3.0 | 0.15 |", "| 6 | B alone | 3.5 | 0.15 |", 1))
    rc = N.main(["--doc", str(bad)] + args[2:] + ["--out", str(tmp_path / "res_bad.json")])
    res = json.loads((tmp_path / "res_bad.json").read_text())
    assert rc == 1 and not res["ok"] and res["triples"]["not_found"] and res["table_rows"]["not_found"]
    # the freeze's own check (sections 4 to 7) is unaffected by the new files and by this section
    rc = N.main(["--doc", str(DOC), "--root", str(ROOT), "--base", str(ROOT / "results/s3dfit"), "--claims", str(ROOT / "results/s3dfit/checks/numcheck_claims.json"), "--out", str(tmp_path / "res_freeze.json"), "--allow", "0.05", "1.3"])
    assert rc == 0
