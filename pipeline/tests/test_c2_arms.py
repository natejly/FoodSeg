"""Unit tests of pipeline/eval/c2_arms.py, the arm scorer of the second sealed plate test (docs/CONFIRM2_PREREG.md, draft of 2026-12-07; sections 2.2, 2.4, 3, 4, 7).

Two kinds of test.  (1) Hand-made numbers: every definition of the draft on synthetic rows whose answer is worked out by hand or by an independent few lines (the blend and its floor, amendment A1, the cap at both size conditions and at
a name outside the table, the fallback, a missed item, the plate total over rows and extras, a crashed cell, the consensus with a missed capture, the statistics against an independent loop, each label rule, each flag, every branch of the
ship rule).  (2) Development rows: the same code on the first sealed set's roots and the validation plates, against numbers that other code already published (cells2.csv, hold2_cells.csv, cells4.csv, hold4_cells.csv,
hold2_plate_totals.csv, identity2.json, the unchanged scorer's summary.json); these tests read the first set's rows of all families only to reproduce numbers that committed files already hold and print no new number.
No row of the second sealed set exists in this file."""
import io
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from eval import c2_arms as C  # noqa: E402
from eval import frozen_score as FS  # noqa: E402
from eval import fullplates_thin as FT  # noqa: E402
from eval.voldial_r2a import log_blend  # noqa: E402

PRIOR_PATH = ROOT / "results" / "fullplates" / "thin" / "prior_table.csv"
B_TEST = 300                                   # bootstrap size of the synthetic tests (the registered B is 10 000; boot1 / boot2 are the unchanged functions)


# ------------------------------------------------------------------------------------------------------------------------------ builders of synthetic roots
TV_COLS = ["scene", "chain_item_id", "item_name", "v_stock", "v_carve", "v_plane", "v_env", "footprint_cm2", "height_med_mm", "gate_path", "carve_available", "identity_pass", "identity_conflict", "inputs_ok",
           "row_status", "cell_status"]


def kept(cid, name="rice", vs=50.0, vc=60.0, vp=40.0, ve=None, A=20.0, h=10.0, path="plane", **kw):
    """One kept chain item as the replay stores it (typed)."""
    d = dict(chain_item_id=cid, item_name=name, v_stock=vs, v_carve=vc, v_plane=vp, v_env=(vs if ve is None else ve), footprint_cm2=A, height_med_mm=h, gate_path=path, carve_available=True,
             identity_pass=True, identity_conflict=False, inputs_ok=True, row_status="ok", cell_status="ok")
    d.update(kw)
    return d


def build(plates):
    """plates: list of (scene, status, [kept items], [(gid, V_g, chain id of the row or None)]).  Returns the typed frames (items, scenes, tv) as the readers give them, with the plate totals
    that the unchanged scorer would publish for the kept items (sum of v_stock over every kept item, rows and extras alike) and 100 / -100 for a crashed cell."""
    it_rows, sc_rows, tv_rows = [], [], []
    for scene, status, kl, gt in plates:
        vs_of = {k["chain_item_id"]: k["v_stock"] for k in kl}
        for gid, vg, row in gt:
            found = row is not None
            vhat = vs_of[row] if found else 0.0
            it_rows.append(dict(scene=scene, gid=gid, V_g=float(vg), V_hat=float(vhat), found=int(found), row_item=(float(row) if found else np.nan), ape=100 * abs(vhat / vg - 1), signed=100 * (vhat / vg - 1),
                                convexity=0.9, true_kcal=0.0, pred_kcal=0.0, true_name="food", family="fam", family_fresh="", mesh_in_old_pool="", recipe="", convex="", variant="", pred_name="", mass_suspect=0))
        vt = sum(g[1] for g in gt)
        if status == "pipeline_failure":
            tot_ape, tot_sgn = 100.0, -100.0
        else:
            tot = sum(vs_of.values())
            tot_ape, tot_sgn = 100 * abs(tot / vt - 1), 100 * (tot / vt - 1)
        sc_rows.append(dict(scene=scene, status=status, n_items=len(kl), extras=0, absorbed=0, tot_v_ape=tot_ape, tot_v_sgn=tot_sgn, n_scored=len(gt), kcal_pop=0, tot_k_ape=np.nan, tot_k_sgn=np.nan))
        for k in kl:
            tv_rows.append(dict(scene=scene, **k))
    items = pd.DataFrame(it_rows).sort_values(["scene", "gid"]).reset_index(drop=True)
    scenes = pd.DataFrame(sc_rows).sort_values("scene").reset_index(drop=True)
    tv = pd.DataFrame(tv_rows, columns=TV_COLS).sort_values(["scene", "chain_item_id"]).reset_index(drop=True)
    return items, scenes, tv


def blend(vp, vc):
    """C1 by hand: exp(0.75 ln F(v_plane) + 0.25 ln F(v_carve)), F(v) = max(v, 1)."""
    return math.exp(0.75 * math.log(max(vp, 1.0)) + 0.25 * math.log(max(vc, 1.0)))


@pytest.fixture(scope="module")
def prior():
    return C.load_prior(PRIOR_PATH)


def chips_geometry(prior, name="tortilla chips"):
    """(t, H, L) of a class-S2 name from the frozen table, with a footprint and a height inside both size conditions."""
    cls, t, H, L = prior.lookup([name], C.CAP_VARIANT)
    assert bool(cls[0])
    return float(t[0]), float(H[0]), float(L[0])


def basic_plates(prior):
    """Plate p1: a plane-path plate with a rice item, a tortilla chip (capped), and an extra (gravy, no row); a missed truth item.  Plate p2: a carve-path plate, one row.  Plate p3: a crashed cell."""
    t, H, L = chips_geometry(prior)
    A = 0.5 * L ** 2 / 100.0
    h = 0.5 * H
    p1 = ("p1", "ok", [kept(1, "rice", 50, 60, 40, A=20, h=10), kept(2, "tortilla chips", 30, 12, 9, A=A, h=h), kept(3, "gravy", 10, 11, 12, A=5, h=3)], [(1, 48.0, 1), (2, 6.0, 2), (3, 100.0, None)])
    p2 = ("p2", "ok", [kept(1, "soup", 80, 70, 90, path="carve", ve=85.0)], [(1, 75.0, 1)])
    p3 = ("p3", "pipeline_failure", [], [(1, 40.0, None), (2, 20.0, None)])
    return build([p1, p2, p3]), (t, A, h)


# ------------------------------------------------------------------------------------------------------------------------------ module hygiene and the tables
def test_import_loads_no_heavy_library():
    code = "import sys; sys.path.insert(0, %r); from eval import c2_arms; bad = [m for m in sys.modules if m.split('.')[0] in ('torch', 'cv2', 'scipy', 'sklearn', 'open3d', 'trimesh', 'PIL', 'matplotlib')]; print(bad)" % str(ROOT / "pipeline")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-500:]
    assert out.stdout.strip() == "[]"


def test_tables_are_consistent():
    assert len(C.ARMS) == len(set(C.ARMS)) == 7 and set(C.ARM_ORDER) == set(C.ARMS)
    for capped, base in C.CAP_ARMS.items():
        assert capped in C.ARMS and base in C.ARMS and base in C.BASE_ARM_IDS
    ids = [c["id"] for c in C.CONTRASTS]
    assert len(ids) == len(set(ids))
    for c in C.CONTRASTS:
        assert c["b"] in C.ARMS and c["a"] in C.ARMS and c["kind"] in ("item", "item_changed", "plate", "cons_item", "cons_plate", "kcal_plate")
    for h in C.HYPOTHESES:
        assert h["contrast"] in ids and h["rule"] in ("h1", "holm", "upper")
    assert [h["id"] for h in C.HYPOTHESES if h["rule"] == "holm"] == ["HA1", "HA2", "HA3", "HA4", "HA5"]
    assert [f["n"] for f in C.FLAGS] == [1, 2, 3, 4, 5] and [f["n"] for f in C.FLAGS if f.get("cap_only")] == [5]
    assert set(C.FLAG_ARMS) == {"T2_C1", "C1", "C2"} and C.SHIP_COMPONENTS == (("C1", "HA1"), ("C2", "HA2"))
    for arm, hid in C.SHIP_COMPONENTS:
        assert arm in C.ARMS and hid in {h["id"] for h in C.HYPOTHESES}
    # the numbers of the text
    assert (C.W_PLANE, C.MIN_CHANGED, C.BIG_ML, C.ALPHA, C.NOT_SUPPORTED_MARGIN, C.SMALL_CHANGE, C.FAIL_STOP, C.B_DEFAULT) == (0.75, 20, 80.0, 0.05, -2.0, 1.0, 0.02, 10000)
    assert C.S2_NAMES == ["crisps", "potato chips", "potato crisps", "taco shell", "tortilla chips"]
    assert (C.WORSE_PP, C.WORSE_SHARE) == (10.0, 0.25) and C.WORSE_SHARE == FT.WORSE_SHARE_MAX


def test_registered_contrast_table_matches_section_2_4():
    d = {c["id"]: c for c in C.CONTRASTS}
    assert (d["D1"]["b"], d["D1"]["a"], d["D1"]["kind"]) == ("T2_C1", "R0", "item")
    assert (d["D2"]["b"], d["D2"]["a"]) == ("C1", "R0") and (d["D3"]["b"], d["D3"]["a"]) == ("C2", "R0")
    assert (d["D4"]["b"], d["D4"]["a"], d["D4"]["kind"]) == ("T2_C1", "C1", "item_changed")
    assert (d["D5"]["b"], d["D5"]["a"], d["D5"]["kind"]) == ("T2_C1", "R0", "plate")
    assert (d["D6"]["b"], d["D6"]["a"], d["D6"]["kind"]) == ("T2_C1", "T2_C1", "cons_item")
    assert (d["D7"]["b"], d["D7"]["a"]) == ("T2_C2", "T2_C1") and not d["D7"]["registered"]
    assert (d["D9"]["b"], d["D9"]["a"], d["D9"]["kind"]) == ("R0", "R0", "cons_item")
    assert d["D8"]["path"] == "K" and d["D8e"]["path"] == "E" and not d["D8"]["registered"] and not d["D8e"]["registered"]
    hyp = {h["id"]: h for h in C.HYPOTHESES}
    assert (hyp["H1"]["contrast"], hyp["HA1"]["contrast"], hyp["HA2"]["contrast"], hyp["HA3"]["contrast"], hyp["HA4"]["contrast"], hyp["HA5"]["contrast"], hyp["R6"]["contrast"]) == ("D1", "D2", "D3", "D4", "D5", "D6", "D9")
    assert hyp["HA3"]["min_n"] == 20 and hyp["H1"]["rule"] == "h1" and hyp["R6"]["rule"] == "upper"


def test_check_modules_refuses_other_bytes(monkeypatch, tmp_path):
    ok = C.check_modules(PRIOR_PATH)
    assert ok["fullplates_thin_sha256"] == C.FT_SHA256 and ok["prior_sha256"] == C.PRIOR_SHA256
    monkeypatch.setattr(C, "FT_SHA256", "0" * 64)
    with pytest.raises(C.Refused, match="fullplates_thin"):
        C.check_modules(PRIOR_PATH)
    monkeypatch.undo()
    other = tmp_path / "prior_table.csv"
    other.write_bytes(PRIOR_PATH.read_bytes() + b"\n")
    with pytest.raises(C.Refused, match="frozen prior table"):
        C.check_modules(other)
    with pytest.raises(C.Refused):
        C.load_prior(other)
    monkeypatch.setattr(FT, "TABLE_SHA256", "1" * 64)
    with pytest.raises(C.Refused, match="frozen-table hash"):
        C.check_modules(PRIOR_PATH)


def test_the_frozen_table_gives_the_five_names_of_class_s2(prior):
    assert prior.names_in(C.CAP_VARIANT) == C.S2_NAMES
    cls, t, H, L = prior.lookup(C.S2_NAMES + ["rice"], C.CAP_VARIANT)
    assert cls.tolist() == [True] * 5 + [False]
    assert np.isfinite(t[:5]).all() and np.isfinite(H[:5]).all() and np.isfinite(L[:5]).all()


# ------------------------------------------------------------------------------------------------------------------------------ the arms (2.2)
def test_base_volumes_formulas_and_the_floor_of_the_blend():
    vs, vc, vp = np.array([50.0, 3.0, 0.4, 100.0, 7.0]), np.array([60.0, 0.0, 0.2, 1.0, 7.0]), np.array([40.0, 9.0, -2.0, 100.0, 7.0])
    out = C.base_volumes(vs, vc, vp)
    assert np.array_equal(out["R0"], vs) and np.array_equal(out["CV"], vc) and np.array_equal(out["C2"], vp)       # unfloored: 0.0, 0.2 and -2.0 stay
    expect = [blend(p, c) for p, c in zip(vp, vc)]
    assert out["C1"] == pytest.approx(expect, rel=1e-12)
    assert out["C1"][1] == pytest.approx(math.exp(0.75 * math.log(9.0)), rel=1e-12)       # F(0) = 1: the carve term vanishes
    assert out["C1"][2] == pytest.approx(1.0, rel=1e-12)                                    # both floored
    assert out["C1"][3] == pytest.approx(100.0 ** 0.75, rel=1e-12)
    assert out["C1"][4] == pytest.approx(7.0, rel=1e-12)                                    # equal volumes: the blend is the volume
    assert out["C1"] == pytest.approx(log_blend(vp, vc, 0.75), rel=1e-12)                    # the committed function


def test_blend_weight_is_three_quarters_on_plane_closing():
    out = C.base_volumes([10.0], [1000.0], [10.0])
    assert out["C1"][0] == pytest.approx(math.exp(0.75 * math.log(10.0) + 0.25 * math.log(1000.0)), rel=1e-12)
    assert out["C1"][0] != pytest.approx(math.exp(0.25 * math.log(10.0) + 0.75 * math.log(1000.0)), rel=1e-3)


@pytest.mark.parametrize("which", [0, 1, 2])
def test_base_volumes_refuse_a_non_finite_volume(which):
    v = [np.array([5.0]), np.array([6.0]), np.array([7.0])]
    v[which] = np.array([np.nan])
    with pytest.raises(ValueError, match="non-finite"):
        C.base_volumes(*v)


def test_amendment_a1_flag_and_plane_volume():
    vp = np.array([np.nan, np.nan, np.nan, np.nan, 12.0, 12.0])
    ve = np.array([0.0, -3.5, 4.0, np.nan, 0.0, 9.0])
    assert C.a1_flag(vp, ve).tolist() == [True, True, False, False, False, False]        # empty plane + envelope not above 0 (zero counts); envelope above 0 or missing: not covered
    used = C.plane_used(vp, ve)
    assert used[0] == 0.0 and used[1] == -3.5 and np.isnan(used[2]) and np.isnan(used[3]) and used[4] == 12.0 and used[5] == 12.0


def test_row_verdict_a1_rows_and_the_collector_flag():
    rows = [kept(1, vs=0.0, vc=5.0, vp=np.nan, ve=0.0, path="plane"),                                     # A1, plane path: v_stock == v_env
            kept(2, vs=5.0, vc=5.0, vp=np.nan, ve=0.0, path="carve"),                                     # A1, carve path: v_stock == v_carve
            kept(3, vs=1.0, vc=5.0, vp=np.nan, ve=0.0, path="plane"),                                     # A1 but v_stock differs from v_env
            kept(4, vs=0.0, vc=5.0, vp=np.nan, ve=0.0, path="plane", identity_conflict=True),             # A1 with a conflict
            kept(5, vs=0.0, vc=5.0, vp=np.nan, ve=2.0, path="plane"),                                     # empty plane with an envelope above 0: not covered
            kept(6, vs=9.0, vc=5.0, vp=9.0, ve=9.0, path="plane", identity_pass=False),                   # a normal row whose collector flag fails
            kept(7, vs=9.0, vc=5.0, vp=9.0, ve=9.0, path="plane"),                                        # a normal row that passes
            kept(8, vs=9.0, vc=5.0, vp=9.0, ve=9.0, path="elsewhere"),                                    # an unknown gate path
            kept(9, vs=0.0, vc=5.0, vp=np.nan, ve=0.0, path="plane", inputs_ok=False)]                    # A1 with inputs not ok
    tv = pd.DataFrame([dict(scene="s", **r) for r in rows])
    v = C.row_verdict(tv)
    assert v["id_pass"].tolist() == [True, True, False, False, False, False, True, True, False]
    assert v["a1"].tolist() == [True, True, True, True, False, False, False, False, True]
    assert v["v_plane_used"].iloc[0] == 0.0 and v["v_plane_used"].iloc[1] == 0.0 and v["v_plane_used"].iloc[6] == 9.0
    assert "A1" in v["id_why"].iloc[2] and "not covered" in v["id_why"].iloc[4]


def _geometry_case(prior, name, dA, dh, vx=1000.0):
    """A kept item of `name` at the footprint L^2/100 + dA and the height H + dh (so dA = dh = 0 sits exactly on both limits), volume vx."""
    t, H, L = chips_geometry(prior, name) if name in C.S2_NAMES else (0.0, 10.0, 100.0)
    A = L ** 2 / 100.0 + dA
    h = H + dh
    v, ch = C.cap_volume([vx], [name], [A], [h], prior)
    return float(v[0]), bool(ch[0]), A * t / 10.0


@pytest.mark.parametrize("name", C.S2_NAMES)
def test_cap_at_the_two_size_conditions(prior, name):
    v, ch, cap = _geometry_case(prior, name, 0.0, 0.0)
    assert ch and v == pytest.approx(cap, rel=1e-12)                                         # both limits are inclusive
    v, ch, _ = _geometry_case(prior, name, 1e-6, 0.0)
    assert not ch and v == 1000.0                                                            # footprint just above L^2/100: no cap
    v, ch, _ = _geometry_case(prior, name, 0.0, 1e-6)
    assert not ch and v == 1000.0                                                            # height just above H: no cap
    v, ch, cap = _geometry_case(prior, name, -1.0, -1.0)
    assert ch and v == pytest.approx(cap, rel=1e-12)


def test_cap_never_raises_a_volume_and_marks_only_real_changes(prior):
    t, H, L = chips_geometry(prior, "potato chips")
    A, h = 0.5 * L ** 2 / 100.0, 0.5 * H
    cap = A * t / 10.0
    v, ch = C.cap_volume([cap * 0.5, cap, cap * 2.0], ["potato chips"] * 3, [A] * 3, [h] * 3, prior)
    assert v.tolist() == pytest.approx([cap * 0.5, cap, cap]) and ch.tolist() == [False, False, True]


def test_cap_outside_the_table_and_exact_name_match(prior):
    t, H, L = chips_geometry(prior, "potato chips")
    A, h = 0.5 * L ** 2 / 100.0, 0.5 * H
    names = ["pizza", "Potato Chips", "potato chip", " potato chips ", "potato chips", "", None, "zzz unlisted dish"]
    v, ch = C.cap_volume([1000.0] * 8, names, [A] * 8, [h] * 8, prior)
    assert ch.tolist() == [False, False, False, True, True, False, False, False]              # exact name, surrounding white space stripped (the module's own normalisation); no case folding, no plural folding
    assert v[0] == 1000.0 and v[4] == pytest.approx(A * t / 10.0) and v[7] == 1000.0
    assert prior.known("pizza") and not prior.known("zzz unlisted dish")                        # "pizza" is in the table (not in the class); the other name is outside the table
    assert prior.unknown(["zzz unlisted dish", "zzz unlisted dish", "potato chips", "pizza"]) == {"zzz unlisted dish": 2}        # a name outside the table is counted
    assert prior.unknown([None]) == {"": 1}


def test_cap_with_a_missing_footprint_or_height_leaves_the_volume(prior):
    t, H, L = chips_geometry(prior, "crisps")
    v, ch = C.cap_volume([500.0, 500.0], ["crisps"] * 2, [np.nan, 5.0], [3.0, np.nan], prior)
    assert v.tolist() == [500.0, 500.0] and ch.tolist() == [False, False]


def test_every_capped_arm_caps_its_own_base(prior):
    t, H, L = chips_geometry(prior, "tortilla chips")
    A, h = 0.5 * L ** 2 / 100.0, 0.5 * H
    cap = A * t / 10.0
    big = 100.0 * cap
    vs, vc, vp = np.array([big]), np.array([big * 2]), np.array([big * 3])
    out, chg = C.arm_volumes(vs, vc, vp, ["tortilla chips"], [A], [h], prior)
    assert out["T2_R0"][0] == pytest.approx(cap) and out["T2_C2"][0] == pytest.approx(cap) and out["T2_C1"][0] == pytest.approx(cap)
    assert all(chg[a][0] for a in C.CAP_ARMS)
    small = np.array([cap * 0.1])                                                             # below the cap on R0, above it on C2 and C1: only those are changed
    out, chg = C.arm_volumes(small, small * 5, small * 20, ["tortilla chips"], [A], [h], prior)
    assert out["T2_R0"][0] == small[0] and not chg["T2_R0"][0] and chg["T2_C2"][0] and chg["T2_C1"][0]
    assert out["T2_C1"][0] == pytest.approx(min(blend(small[0] * 20, small[0] * 5), cap))
    assert set(out) == set(C.ARM_ORDER) and set(chg) == set(C.CAP_ARMS)


# ------------------------------------------------------------------------------------------------------------------------------ the readers
def _csv(rows):
    return pd.read_csv(io.StringIO(rows), dtype=str, keep_default_na=False)


def test_typed_items_reads_only_the_arm_and_sorts():
    d = _csv("arm,scene,gid,found,row_item,V_g,V_hat,ape,signed,true_name,family\n"
             "BASE,s2,1,1,1,10,9,10,-10,rice,f\nFROZEN1,s2,2,0,,5,0,100,-100,pea,f\nFROZEN1,s1,10,1,3.0,20,22,10,10,rice,g\nFROZEN1,s2,1,1,1,10,9,10,-10,rice,f\n")
    x = C.typed_items(d)
    assert x[["scene", "gid"]].values.tolist() == [["s1", 10], ["s2", 1], ["s2", 2]]
    assert x["found"].tolist() == [1, 1, 0] and x["row_item"].iloc[0] == 3.0 and np.isnan(x["row_item"].iloc[2])
    assert x["V_g"].tolist() == [20.0, 10.0, 5.0]
    with pytest.raises(C.Refused, match="no row of arm"):
        C.typed_items(d, arm="CAP")
    with pytest.raises(C.Refused, match="lacks the columns"):
        C.typed_items(d.drop(columns=["V_hat"]))
    dup = pd.concat([d, d.iloc[[2]]], ignore_index=True)
    with pytest.raises(C.Refused, match="duplicate"):
        C.typed_items(dup)


def test_typed_scenes_and_replay_refusals():
    d = _csv("arm,scene,status,n_items,extras,absorbed,tot_v_ape,tot_v_sgn,n_scored,kcal_pop\nFROZEN1,b,ok,3,1,0,12.5,-12.5,2,0\nFROZEN1,a,pipeline_failure,0,0,0,100,-100,2,0\nBASE,a,ok,1,0,0,1,1,1,0\n")
    x = C.typed_scenes(d)
    assert x["scene"].tolist() == ["a", "b"] and x["status"].tolist() == ["pipeline_failure", "ok"] and x["n_items"].tolist() == [0, 3]
    with pytest.raises(C.Refused, match="duplicate"):
        C.typed_scenes(pd.concat([d, d.iloc[[0]]], ignore_index=True))
    tv = pd.DataFrame([dict(arm="FROZEN1", capture="T2", **kept(1)), dict(arm="FROZEN1", capture="T2", **kept(2))]).assign(scene="s")
    raw = tv.astype(str)
    got = C.typed_replay(raw)
    assert got["chain_item_id"].tolist() == [1, 2] and got["identity_pass"].tolist() == [True, True] and got["v_stock"].tolist() == [50.0, 50.0]
    with pytest.raises(C.Refused, match="not all of arm"):
        C.typed_replay(raw.assign(arm="BASE"))
    with pytest.raises(C.Refused, match="not all of capture"):
        C.typed_replay(raw.assign(capture="T0"))
    with pytest.raises(C.Refused, match="duplicate"):
        C.typed_replay(pd.concat([raw, raw.iloc[[0]]], ignore_index=True))
    with pytest.raises(C.Refused, match="lacks the columns"):
        C.typed_replay(raw.drop(columns=["v_env"]))
    assert np.isnan(C.typed_replay(raw.assign(v_plane=""))["v_plane"]).all()                      # an empty cell is NaN, never 0


# ------------------------------------------------------------------------------------------------------------------------------ stage 1 and stage 2 on synthetic plates
def published_of(items, scenes):
    """What the unchanged scorer's summary.json holds for FROZEN1 of the numbers stage 1 reads (the median error of R0, the signed median of the found items, the per-plate median)."""
    f = items["found"].to_numpy(int) == 1
    return {"absolute": {"FROZEN1": {"median_ape": [float(np.median(items["ape"])), 0.0, 0.0], "median_signed_found": [float(np.median(items["signed"][f])), 0.0, 0.0],
                                     "per_scan_volume_ape": [float(np.median(scenes["tot_v_ape"])), 0.0, 0.0]}}}


def test_stage1_on_clean_synthetic_plates(prior):
    (items, scenes, tv), _ = basic_plates(prior)
    j = C.stage1_join("syn", items, scenes, tv)
    assert j.facts["fallback_items"] == 0 and j.facts["crashed_plates"] == ["p3"] and j.facts["fallback_plates"] == [] and j.facts["found"] == 3 and j.facts["missed"] == 3
    assert j.items["V_R0"].tolist() == [50.0, 30.0, 0.0, 80.0, 0.0, 0.0]                 # found items take v_stock, missed items 0
    assert j.plates.set_index("scene")["gate_path"].to_dict() == {"p1": "plane", "p2": "carve", "p3": "none"}
    rec = C.identity_record(j, published_of(items, scenes))
    assert rec["passed"] and rec["r0_median"]["equal"] and rec["plates_failing"] == 0 and not rec["above_pass_limit"]
    assert rec["item_checks"]["found_items"] == 3 and rec["item_checks"]["v_stock_equals_v_hat"] == 3
    assert rec["plate_checks"]["total_equals_published_tot_v_ape"] == 3 and rec["plate_checks"]["plates_with_row_count_equal_to_n_items"] == 3
    ape = [100 * abs(50 / 48 - 1), 100 * abs(30 / 6 - 1), 100.0, 100 * abs(80 / 75 - 1), 100.0, 100.0]
    assert rec["r0_median"]["recomputed"] == pytest.approx(float(np.median(ape)), rel=1e-12) and float(np.median(ape)) == 100.0


def test_identity_median_must_equal_the_published_one(prior):
    (items, scenes, tv), _ = basic_plates(prior)
    j = C.stage1_join("syn", items, scenes, tv)
    pub = published_of(items, scenes)
    assert C.identity_record(j, pub)["passed"]
    pub["absolute"]["FROZEN1"]["median_ape"][0] += 2e-9                                    # more than 1e-9 apart
    rec = C.identity_record(j, pub)
    assert not rec["passed"] and not rec["r0_median"]["equal"]
    pub["absolute"]["FROZEN1"]["median_ape"][0] -= 1.5e-9                                   # 0.5e-9 apart: equal
    assert C.identity_record(j, pub)["r0_median"]["equal"]


def test_stage2_arm_volumes_and_plate_totals_by_hand(prior):
    (items, scenes, tv), (t, A, h) = basic_plates(prior)
    cap = A * t / 10.0
    assert cap < 9.0                                                                           # the cap binds on every arm of the chip item
    j2 = C.stage2_arms(C.stage1_join("syn", items, scenes, tv), prior)
    it = j2.items.set_index(["scene", "gid"])
    assert [it.loc[("p1", 1), f"V_{a}"] for a in ("R0", "CV", "C2")] == [50.0, 60.0, 40.0]
    assert it.loc[("p1", 1), "V_C1"] == pytest.approx(blend(40.0, 60.0), rel=1e-12) and it.loc[("p1", 1), "V_T2_C1"] == pytest.approx(blend(40.0, 60.0), rel=1e-12)      # rice is not in the class
    assert [it.loc[("p1", 2), f"V_{a}"] for a in ("R0", "CV", "C2")] == [30.0, 12.0, 9.0] and it.loc[("p1", 2), "V_C1"] == pytest.approx(blend(9.0, 12.0), rel=1e-12)
    assert [it.loc[("p1", 2), f"V_{a}"] for a in ("T2_R0", "T2_C2", "T2_C1")] == pytest.approx([cap] * 3, rel=1e-12)
    assert [bool(it.loc[("p1", 2), f"chg_{a}"]) for a in C.CAP_ARMS] == [True] * 3 and not any(it.loc[("p1", 1), f"chg_{a}"] for a in C.CAP_ARMS)
    assert [it.loc[("p1", 3), f"V_{a}"] for a in C.ARM_ORDER] == [0.0] * 7                       # the missed item: volume 0 in every arm, error 100
    assert [C.ape_col(j2.items, a)[2] for a in C.ARM_ORDER] == [100.0] * 7
    assert it.loc[("p2", 1), "V_C2"] == 90.0 and it.loc[("p2", 1), "V_CV"] == 70.0 and it.loc[("p2", 1), "V_C1"] == pytest.approx(blend(90.0, 70.0), rel=1e-12)
    pl = j2.plates.set_index("scene")
    vt1 = 48.0 + 6.0 + 100.0
    expect = {"R0": 50 + 30 + 10, "CV": 60 + 12 + 11, "C2": 40 + 9 + 12, "C1": blend(40, 60) + blend(9, 12) + blend(12, 11), "T2_R0": 50 + cap + 10, "T2_C2": 40 + cap + 12, "T2_C1": blend(40, 60) + cap + blend(12, 11)}
    for arm, v in expect.items():                                                              # the plate total sums rows and the extra (no row) alike
        assert pl.loc["p1", f"T_{arm}"] == pytest.approx(v, rel=1e-12)
        assert pl.loc["p1", f"E_{arm}"] == pytest.approx(100 * abs(v / vt1 - 1), rel=1e-12) and pl.loc["p1", f"S_{arm}"] == pytest.approx(100 * (v / vt1 - 1), rel=1e-12)
    assert pl.loc["p1", "NR_R0"] == 10.0 and pl.loc["p1", "NR_CV"] == 11.0 and pl.loc["p1", "NR_C2"] == 12.0 and pl.loc["p1", "NR_C1"] == pytest.approx(blend(12, 11), rel=1e-12)
    assert pl.loc["p2", "NR_R0"] == 0.0
    for arm in C.ARM_ORDER:                                                                    # a crashed cell: every scored item missed, total 0, error 100
        assert pl.loc["p3", f"T_{arm}"] == 0.0 and pl.loc["p3", f"E_{arm}"] == 100.0 and pl.loc["p3", f"S_{arm}"] == -100.0
    assert j2.facts["changed_items"]["T2_C1"] == {"found_items": 1, "served_rows": 1, "non_row_rows": 0}
    assert j2.facts["in_class_names_kept"] == {"tortilla chips": 1}
    assert j2.facts["names_outside_table_kept_items"] == {n: 1 for n in ("rice", "gravy", "soup") if not prior.known(n)}


def test_a_changed_extra_counts_as_a_changed_row_not_a_found_item(prior):
    t, H, L = chips_geometry(prior, "crisps")
    A, h = 0.5 * L ** 2 / 100.0, 0.5 * H
    p = ("q", "ok", [kept(1, "rice", 50, 60, 40), kept(2, "crisps", 300, 400, 500, A=A, h=h)], [(1, 50.0, 1)])
    items, scenes, tv = build([p])
    j2 = C.stage2_arms(C.stage1_join("syn", items, scenes, tv), prior)
    assert j2.facts["changed_items"]["T2_C1"] == {"found_items": 0, "served_rows": 1, "non_row_rows": 1}
    assert j2.plates["NR_T2_C1"].iloc[0] == pytest.approx(A * t / 10.0, rel=1e-12)             # the capped extra lowers the plate total


def _one_plate_root(extra_rows=(), drop_row=None, mutate=None, n_plates=1):
    """A root of `n_plates` identical plates of three rows (found items with ids 1 to 3, v_stock 10, 20, 30); `mutate(tv)` edits the replay afterwards."""
    plates = []
    for k in range(n_plates):
        kl = [kept(1, "rice", 10, 11, 12), kept(2, "pea", 20, 21, 22), kept(3, "bean", 30, 31, 32)] + list(extra_rows)
        plates.append((f"q{k:03d}", "ok", kl, [(1, 11.0, 1), (2, 19.0, 2), (3, 33.0, 3)]))
    items, scenes, tv = build(plates)
    if drop_row is not None:
        tv = tv[~((tv["scene"] == "q000") & (tv["chain_item_id"] == drop_row))].reset_index(drop=True)
    if mutate is not None:
        mutate(tv)
    return items, scenes, tv


def test_a_found_item_without_replay_row_takes_the_shipped_volume_in_every_arm(prior):
    items, scenes, tv = _one_plate_root(drop_row=2)
    j = C.stage1_join("syn", items, scenes, tv)
    assert j.facts["fallback_found_items"] == 1 and j.facts["fallback_plates"] == ["q000"] and j.plates["plate_failed"].tolist() == [False]
    j2 = C.stage2_arms(j, prior)
    it = j2.items.set_index("gid")
    assert [it.loc[2, f"V_{a}"] for a in C.ARM_ORDER] == [20.0] * 7                            # published V_hat of the item in every arm
    assert [it.loc[1, f"V_{a}"] for a in ("R0", "CV", "C2")] == [10.0, 11.0, 12.0]
    pl = j2.plates.iloc[0]
    assert pl["T_R0"] == pytest.approx(60.0) and pl["T_C2"] == pytest.approx(12.0 + 32.0 + 20.0) and pl["T_CV"] == pytest.approx(11.0 + 31.0 + 20.0)    # the unserved item adds its v_stock to every arm's total
    assert pl["n_served"] == 2 and pl["n_fallback_items"] == 1 and pl["fallback"]
    assert not j2.items["fallback"].iloc[0] and bool(it.loc[2, "fallback"]) and j2.items["has_row"].tolist() == [True, False, True]


def test_a_row_that_fails_its_identity_flag_is_a_fallback_item(prior):
    items, scenes, tv = _one_plate_root(mutate=lambda t: t.__setitem__("identity_pass", [True, False, True]))
    j2 = C.stage2_arms(C.stage1_join("syn", items, scenes, tv), prior)
    it = j2.items.set_index("gid")
    assert [it.loc[2, f"V_{a}"] for a in C.ARM_ORDER] == [20.0] * 7 and j2.facts["fallback_found_items"] == 1 and j2.facts["rows_failing_verdict"] == 1
    assert j2.plates["T_C2"].iloc[0] == pytest.approx(12.0 + 20.0 + 32.0)


def test_a_vstock_that_differs_from_the_published_item_volume_fails_the_plate(prior):
    items, scenes, tv = _one_plate_root(mutate=lambda t: t.__setitem__("v_stock", [10.0, 20.0 * (1 + 1e-5), 30.0]))
    j = C.stage1_join("syn", items, scenes, tv)
    assert j.plates["plate_failed"].tolist() == [True] and j.plates["total_ok"].tolist() == [False]
    j2 = C.stage2_arms(j, prior)
    assert j2.items["fallback"].tolist() == [True, True, True]                                # none of the plate's items is served
    assert j2.items["V_C2"].tolist() == [10.0, 20.0, 30.0] and j2.plates["T_C2"].iloc[0] == pytest.approx(60.0)       # the published volumes, in every arm
    inside = _one_plate_root(mutate=lambda t: t.__setitem__("v_stock", [10.0, 20.0 * (1 + 1e-9), 30.0]))
    assert C.stage1_join("syn", *inside).facts["fallback_items"] == 0                           # a difference of 1e-9 relative passes the item and the plate check


def test_item_identity_tolerance_is_one_millionth_relative(prior):
    items, scenes, tv = _one_plate_root()
    ok = C.stage1_join("syn", items.assign(V_hat=items["V_hat"] * np.array([1.0, 1 + 5e-7, 1.0])), scenes, tv)       # the published volume of item 2 is 5e-7 off: still equal
    assert ok.facts["fallback_items"] == 0
    bad = C.stage1_join("syn", items.assign(V_hat=items["V_hat"] * np.array([1.0, 1 + 2e-6, 1.0])), scenes, tv)      # 2e-6 off: that item takes the published volume, the plate stays served
    assert bad.facts["fallback_found_items"] == 1 and bad.items["fallback"].tolist() == [False, True, False] and not bad.plates["plate_failed"].iloc[0]


def test_plate_total_tolerance_is_one_millionth_relative(prior):
    items, scenes, tv = _one_plate_root()
    off = lambda eps: C.stage1_join("syn", items, scenes.assign(tot_v_ape=scenes["tot_v_ape"] * (1 + eps), tot_v_sgn=scenes["tot_v_sgn"] * (1 + eps)), tv)       # noqa: E731
    assert off(5e-7).plates["plate_failed"].tolist() == [False] and off(5e-7).plates["total_ok"].tolist() == [True]          # the published plate error 5e-7 relative off: still equal
    bad = off(5e-6)
    assert bad.plates["plate_failed"].tolist() == [True] and bad.plates["total_ok"].tolist() == [False]                      # 5e-6 off: the plate fails (the tolerance is 1e-6, not 1e-5)
    assert off(2e-6).plates["plate_failed"].tolist() == [True]


def test_the_plate_total_of_r0_is_the_sum_of_the_published_volumes_whatever_the_replays_v_stock_says_within_the_tolerance(prior):
    items, scenes, tv = _one_plate_root(mutate=lambda t: t.__setitem__("v_stock", [10.0, 20.0 + 1e-6, 30.0]))                  # item 2: v_stock 5e-8 relative off; item and plate still agree
    j = C.stage1_join("syn", items, scenes, tv)
    assert j.plates["plate_failed"].tolist() == [False] and j.items["fallback"].tolist() == [False, False, False]
    assert j.plates["T_R0"].iloc[0] == pytest.approx(60.0, rel=1e-13, abs=0)                                                  # R0 is the published volume (10 + 20 + 30), not the replay's number
    assert j.plates["E_R0"].iloc[0] == pytest.approx(100.0 * (1.0 - 60.0 / float(items["V_g"].sum())), rel=1e-12)


def test_more_replay_rows_than_chain_items_fails_the_plate(prior):
    items, scenes, tv = _one_plate_root(extra_rows=[kept(4, "gravy", 5, 6, 7)])
    scenes["n_items"] = 3                                                                     # the chain kept three items; the replay holds four
    j = C.stage1_join("syn", items, scenes, tv)
    assert j.plates["plate_failed"].tolist() == [True] and j.plates["fallback"].tolist() == [True]


def test_the_two_percent_rule_of_stage_1(prior):
    def run(n_bad):
        items, scenes, tv = _one_plate_root(n_plates=100, mutate=lambda t: t.__setitem__("identity_pass", ~t["scene"].isin([f"q{k:03d}" for k in range(n_bad)]).to_numpy()))
        return C.identity_record(C.stage1_join("syn", items, scenes, tv), published_of(items, scenes))
    assert run(0)["passed"]
    r2, r3 = run(2), run(3)
    assert r2["plates_failing"] == 2 and not r2["above_pass_limit"] and r2["passed"]    # 2 of 100 plates: not more than 2 %
    assert r3["plates_failing"] == 3 and r3["above_pass_limit"] and not r3["passed"]    # 3 of 100: more than 2 %


def test_stage1_refusals(prior):
    items, scenes, tv = _one_plate_root()
    with pytest.raises(C.Refused, match="no plate has a scored ground-truth item"):                  # a plate without a scored item is not counted (2.4); with none left there is nothing to score
        C.stage1_join("syn", items[items["gid"] != 3].iloc[0:0], scenes, tv)
    with pytest.raises(C.Refused, match="scenes of rows_scenes.csv and rows_items.csv differ"):
        C.stage1_join("syn", items, scenes.iloc[0:0], tv)
    with pytest.raises(C.Refused, match="not scored scenes"):
        C.stage1_join("syn", items, scenes, pd.concat([tv, tv.assign(scene="zzz")], ignore_index=True))
    with pytest.raises(C.Refused, match="without a row item"):
        C.stage1_join("syn", items.assign(row_item=np.nan), scenes, tv)
    with pytest.raises(C.Refused, match="share one chain item"):
        C.stage1_join("syn", items.assign(row_item=1.0), scenes, tv)
    with pytest.raises(C.Refused, match="positive true volume"):
        C.stage1_join("syn", items.assign(V_g=[11.0, 0.0, 33.0]), scenes, tv)
    with pytest.raises(C.Refused, match="tot_v_sgn and tot_v_ape disagree"):
        C.stage1_join("syn", items, scenes.assign(tot_v_sgn=scenes["tot_v_sgn"] + 1.0), tv)
    C.stage1_join("syn", items, scenes, tv.assign(gate_path=["plane", "carve", "plane"][:len(tv)] + ["plane"] * max(0, len(tv) - 3)))            # no refusal any more (DECISIONS_13 d): the plate is in no stratum and counted


def test_a1_rows_ride_through_stage_2_with_the_envelope_as_plane_volume(prior):
    p = ("a", "ok", [kept(1, "rice", 0.0, 5.0, np.nan, ve=0.0, path="plane"), kept(2, "pea", 20.0, 21.0, 22.0, path="plane", ve=20.0)], [(1, 4.0, 1), (2, 19.0, 2)])
    items, scenes, tv = build([p])
    tv["v_env"] = [0.0, 20.0]
    items.loc[items["gid"] == 1, "V_hat"] = 0.0
    j = C.stage1_join("syn", items, scenes, tv)
    assert j.facts["a1_rows"] == 1 and j.facts["a1_rows_that_are_rows"] == 1 and j.facts["fallback_items"] == 0
    j2 = C.stage2_arms(j, prior)
    it = j2.items.set_index("gid")
    assert it.loc[1, "V_C2"] == 0.0 and it.loc[1, "V_R0"] == 0.0 and it.loc[1, "V_CV"] == 5.0 and it.loc[1, "V_C1"] == pytest.approx(blend(0.0, 5.0), rel=1e-12)
    assert C.ape_col(j2.items, "C2")[0] == 100.0                                              # a found item of volume 0 has error 100


# ------------------------------------------------------------------------------------------------------------------------------ statistics: the unchanged boot1 / boot2 / holm of the first scorer (3.5)
def indep_boot2(a, b, labels, B):
    """3.5 written out again from the text: scenes drawn with all their items, both arms resampled jointly, default_rng(0) afresh, 2.5 / 97.5 percentiles, p = min(1, 2 (1 + min(#{d <= 0}, #{d >= 0})) / (B + 1))."""
    labels = np.asarray(labels, object)
    names = sorted(set(labels.tolist()))
    where = [np.flatnonzero(labels == s) for s in names]
    rng = np.random.default_rng(0)
    d = np.empty(B)
    for k in range(B):
        pick = rng.integers(0, len(names), len(names))
        sel = np.concatenate([where[i] for i in pick])
        d[k] = np.median(a[sel]) - np.median(b[sel])
    return {"point": float(np.median(a) - np.median(b)), "lo": float(np.percentile(d, 2.5)), "hi": float(np.percentile(d, 97.5)),
            "p": min(1.0, 2 * (1 + min(int((d <= 0).sum()), int((d >= 0).sum()))) / (B + 1))}


def _rand_case(seed=3, n=60, n_sc=12):
    rng = np.random.default_rng(seed)
    labels = np.array([f"s{k % n_sc:02d}" for k in range(n)], object)
    a = rng.gamma(2.0, 8.0, n)
    b = a + rng.normal(-2.0, 4.0, n)
    return a, b, labels


def test_paired_is_the_unchanged_boot2_and_agrees_with_an_independent_loop():
    a, b, labels = _rand_case()
    got = C.paired(a, b, labels, B=B_TEST)
    ref = FS.boot2(a, b, labels, np.median, B_TEST)
    assert {k: got[k] for k in ref} == ref
    ind = indep_boot2(a, b, labels, B_TEST)
    for k in ("point", "lo", "hi", "p"):
        assert got[k] == pytest.approx(ind[k], rel=1e-12, abs=1e-12)
    assert got["point"] == pytest.approx(np.median(a) - np.median(b)) and got["n"] == 60 and got["n_scenes"] == 12
    with pytest.raises(ValueError):
        C.paired(a, b[:-1], labels[:-1].tolist() + ["x"])


def test_single_is_the_unchanged_boot1():
    a, _, labels = _rand_case()
    s = C.single(a, labels, B=B_TEST)
    p, lo, hi = FS.boot1(a, labels, np.median, B_TEST)
    assert (s["point"], s["lo"], s["hi"]) == (p, lo, hi)
    e = C.single([], [], B=B_TEST)
    assert np.isnan(e["point"]) and np.isnan(e["lo"])


def test_seeded_copy_equals_boot2_at_seed_zero_and_differs_at_another_seed():
    a, b, labels = _rand_case()
    assert C.boot2_seeded(a, b, labels, B=B_TEST, seed=0) == FS.boot2(a, b, labels, np.median, B_TEST)
    other = C.boot2_seeded(a, b, labels, B=B_TEST, seed=20270001)
    assert other["point"] == FS.boot2(a, b, labels, np.median, B_TEST)["point"] and (other["lo"], other["hi"]) != (FS.boot2(a, b, labels, np.median, B_TEST)["lo"], FS.boot2(a, b, labels, np.median, B_TEST)["hi"])
    assert C.boot2_seeded([], [], [], B=10)["n"] == 0


def test_bootstrap_p_value_formula_at_the_edges():
    a = np.full(12, 5.0)
    labels = np.array([f"s{k}" for k in range(12)], object)
    r = C.paired(a, a - 10.0, labels, B=200)                                                    # every draw is +10: #{d <= 0} = 0 -> p = 2 (1 + 0) / 201
    assert r["p"] == pytest.approx(2.0 / 201.0) and r["lo"] == 10.0 and r["hi"] == 10.0
    r0 = C.paired(a, a, labels, B=200)                                                          # every draw 0: both counts 200 -> min(1, 2 * 201 / 201) = 1
    assert r0["p"] == 1.0


def test_contrast_items_sign_and_direction_are_arm_b_minus_arm_a():
    vg = np.full(8, 100.0)
    items = pd.DataFrame({"scene": [f"s{k // 2}" for k in range(8)], "gid": range(8), "V_g": vg, "found": 1})
    items["V_R0"] = vg * 1.30                                                                   # error 30
    items["V_C1"] = vg * 1.10                                                                   # error 10 (better)
    d = C.contrast_items(items, "C1", "R0", B=B_TEST)
    assert d["point"] == pytest.approx(-20.0) and d["hi"] < 0 and d["share_improved"] == 1.0 and d["share_worse"] == 0.0 and d["median_of_item_diffs"] == pytest.approx(-20.0)
    back = C.contrast_items(items, "R0", "C1", B=B_TEST)
    assert back["point"] == pytest.approx(20.0) and back["lo"] > 0
    masked = C.contrast_items(items, "C1", "R0", mask=np.arange(8) < 3, B=B_TEST)
    assert masked["n"] == 3


def test_contrast_plates_uses_the_plate_errors():
    pl = pd.DataFrame({"scene": [f"s{k}" for k in range(10)], "E_R0": np.full(10, 12.0), "E_C1": np.full(10, 9.0)})
    d = C.contrast_plates(pl, "C1", "R0", B=B_TEST)
    assert d["point"] == pytest.approx(-3.0) and d["n"] == 10 and d["hi"] < 0


def test_boot2_all_scenes_skips_and_counts_resamples_without_a_changed_item():
    n_sc = 5
    labels = np.array([f"s{k // 2}" for k in range(2 * n_sc)], object)
    x = np.arange(10, dtype=float)
    y = x + 1.0
    mask = labels == "s0"
    d = C.boot2_all_scenes(x, y, mask, labels, B=400)
    rng = np.random.default_rng(0)
    skipped = sum(1 for _ in range(400) if 0 not in rng.integers(0, n_sc, n_sc))
    assert d["skipped"] == skipped and 0 < skipped < 400 and d["n"] == 2 and d["point"] == pytest.approx(-1.0)
    assert np.isnan(C.boot2_all_scenes(x, y, np.zeros(10, bool), labels, B=10)["point"])


def test_absolute_items_fields_by_hand():
    vg = np.full(5, 8.0)                                                                       # errors of 12.5 % and 25 % are exact in binary: no rounding noise at the limits
    items = pd.DataFrame({"scene": ["a", "a", "b", "b", "c"], "gid": range(5), "V_g": vg, "found": [1, 1, 1, 0, 1], "V_R0": [8.0, 9.0, 6.0, 0.0, 24.0]})
    r = C.absolute_items(items, "R0", B_TEST)
    ape = np.array([0.0, 12.5, 25.0, 100.0, 200.0])
    assert r["n_items"] == 5 and r["n_scenes"] == 3 and r["n_found"] == 4 and r["missed_share"] == pytest.approx(0.2)
    assert r["median_ape"]["point"] == 25.0 and r["median_signed_found"]["point"] == pytest.approx(np.median([0.0, 12.5, -25.0, 200.0]))
    assert r["share_le_10"] == pytest.approx(1 / 5) and r["share_le_20"] == pytest.approx(2 / 5)
    assert r["mean_ape"] == pytest.approx(ape.mean()) and r["mean_ape_cap100"] == pytest.approx(np.minimum(ape, 100).mean()) and r["p90_ape"] == pytest.approx(160.0)
    pl = pd.DataFrame({"scene": ["a", "b"], "E_R0": [4.0, 10.0], "S_R0": [-4.0, 10.0]})
    q = C.absolute_plates(pl, "R0", B_TEST)
    assert q["n_plates"] == 2 and q["median_ape"]["point"] == 7.0 and q["median_signed"] == 3.0 and q["mean_ape"] == 7.0


def test_share_within_a_limit_is_inclusive():
    assert C.share_le(10.0)(np.array([10.0, 10.0000001, 9.9])) == pytest.approx(2 / 3)
    assert C.p90([1.0, 2.0, 3.0, 4.0, 5.0]) == pytest.approx(4.6)


# ------------------------------------------------------------------------------------------------------------------------------ the consensus over three captures (2.2)
def cap_frame(r0, c1=None, found=None, vg=100.0, scenes=None):
    n = len(r0)
    d = pd.DataFrame({"scene": scenes or ["s"] * n, "gid": range(n), "V_g": np.full(n, float(vg)), "family": "f", "found": (np.array(found) if found is not None else (np.array(r0) > 0).astype(int))})
    d["V_R0"] = r0
    d["V_C1"] = r0 if c1 is None else c1
    return d


def test_consensus_is_the_median_over_the_captures_and_a_missed_item_counts_zero():
    c1, c2, c3 = cap_frame([10.0, 0.0, 50.0, 0.0]), cap_frame([30.0, 40.0, 0.0, 0.0]), cap_frame([20.0, 60.0, 70.0, 0.0])
    cons = C.consensus_items([c1, c2, c3], arms=("R0", "C1"))
    assert cons["C_R0"].tolist() == [20.0, 40.0, 50.0, 0.0]                                    # item 3 missed in capture 2 (0): median(50, 0, 70) = 50; item 4 missed three times: 0
    assert cons["found_all"].tolist() == [True, False, False, False]
    mean3 = C.consensus_items([c1, c2, c3], arms=("R0",), how="mean")
    assert mean3["C_R0"].tolist() == pytest.approx([20.0, 100 / 3, 40.0, 0.0])
    two = C.consensus_items([c1, c2], arms=("R0",), how="median")                              # version 7, rule 3 (as corrected): the mean of the two volumes, a missed item counting 0
    assert two["C_R0"].tolist() == [20.0, 20.0, 25.0, 0.0]                                     # items 2 and 3 are found in one capture only: HALF their volume (40 / 2, 50 / 2), as in the committed rows mean12 and mean13
    assert C.consensus_items([c1, c2], arms=("R0",), how="mean")["C_R0"].tolist() == [20.0, 20.0, 25.0, 0.0]
    assert C.ape_of(two["C_R0"], two["V_g"]).tolist() == [80.0, 80.0, 75.0, 100.0]             # the error of an item found in one capture is computed from its half volume
    assert two["found_n"].tolist() == [2, 1, 1, 0] and two["found_all"].tolist() == [True, False, False, False]
    assert C.consensus_found(two).tolist() == [True, False, False, False]                      # the item counts as found only if found in BOTH captures
    assert C.consensus_found(cons).tolist() == [True, True, True, False]                       # three captures (unchanged): found in at least 2 of the 3 (item 1 in all three, items 2 and 3 in two)
    assert C.consensus_found(C.consensus_items([c1, c2, cap_frame([20.0, 60.0, 70.0, 0.0])], arms=("R0",))).tolist() == [True, True, True, False]


class _Ctx:
    """The part of Ctx that s_consensus_all reads: which roles exist, their stage-2 item tables, the bootstrap size and the cache."""
    B = 60

    def __init__(self, frames):
        self.frames, self.memo = frames, {}

    def has(self, role):
        return role in self.frames

    def items(self, role):
        return self.frames[role]

    def cached(self, key, fn):
        if key not in self.memo:
            self.memo[key] = fn()
        return self.memo[key]


def _s12_frame(r0, found):
    d = cap_frame(r0, found=found, scenes=["a", "a", "b", "b"])
    for a in C.ARM_ORDER:
        d[f"V_{a}"] = d["V_R0"]
    return d


def test_s12_the_consensus_of_two_captures_is_the_mean_with_a_miss_counted_zero_and_an_item_counts_as_found_only_if_found_in_both():
    f1 = _s12_frame([100.0, 100.0, 0.0, 100.0], [1, 1, 0, 1])
    f2 = _s12_frame([100.0, 0.0, 100.0, 100.0], [1, 0, 1, 1])
    f3 = _s12_frame([100.0, 100.0, 100.0, 100.0], [1, 1, 1, 1])
    out = C.s_consensus_all(_Ctx({"main": f1, "rep2": f2, "rep3": f3}))
    two = out["mean_of_two_1_2"]["R0"]
    assert two["median_ape"]["point"] == pytest.approx(25.0) and two["n_items"] == 4 and two["mean_ape"] == pytest.approx(25.0)    # volumes 100, 50, 50, 100: an item found in one capture has half its volume (error 50, not 100)
    assert two["median_signed_consensus_found"]["point"] == pytest.approx(0.0)                       # items 1 and 4 are the only ones found in BOTH captures (items 2 and 3: positive consensus, not found)
    assert two["paired_vs_capture_1"]["point"] == pytest.approx(np.median([0.0, 50.0, 50.0, 0.0]) - np.median([0.0, 0.0, 100.0, 0.0]))
    three = out["median_of_three"]["R0"]                                                             # three captures: unchanged (the median; found in at least 2 of 3)
    assert three["median_ape"]["point"] == pytest.approx(0.0) and three["median_signed_consensus_found"]["point"] == pytest.approx(0.0)
    assert out["mean_of_two_1_3"]["R0"]["median_ape"]["point"] == pytest.approx(np.median([0.0, 0.0, 50.0, 0.0]))


def test_consensus_refuses_misaligned_or_different_truth():
    c1, c2 = cap_frame([10.0, 20.0, 30.0]), cap_frame([10.0, 20.0, 30.0])
    with pytest.raises(C.Refused, match="same \\(scene, gid\\)"):
        C.consensus_items([c1, c2.iloc[::-1].reset_index(drop=True)], arms=("R0",))
    with pytest.raises(C.Refused, match="same \\(scene, gid\\)"):
        C.consensus_items([c1, c2.iloc[:2]], arms=("R0",))
    with pytest.raises(C.Refused, match="true volume"):
        C.consensus_items([c1, c2.assign(V_g=101.0)], arms=("R0",))


def test_consensus_plate_totals_and_a_crashed_cell():
    mk = lambda t: pd.DataFrame({"scene": ["a", "b"], "true_total": [100.0, 200.0], "T_R0": t, "T_C1": t})            # noqa: E731
    pl = C.consensus_plates([mk([100.0, 0.0]), mk([90.0, 210.0]), mk([130.0, 190.0])], arms=("R0",))
    assert pl["CT_R0"].tolist() == [100.0, 190.0] and pl["CE_R0"].tolist() == pytest.approx([0.0, 5.0])      # plate b crashed in capture 1: its total counts 0
    with pytest.raises(C.Refused):
        C.consensus_plates([mk([1.0, 2.0]), mk([1.0, 2.0]).iloc[::-1].reset_index(drop=True)], arms=("R0",))


def test_contrast_consensus_is_the_consensus_error_minus_capture_one():
    scenes = [f"s{k // 2}" for k in range(6)]
    c1 = cap_frame([60.0, 130.0, 100.0, 150.0, 70.0, 100.0], vg=100.0, scenes=scenes)                                  # errors 40, 30, 0, 50, 30, 0
    c2 = cap_frame([100.0, 100.0, 100.0, 100.0, 100.0, 100.0], vg=100.0, scenes=scenes)
    c3 = cap_frame([100.0, 100.0, 100.0, 100.0, 100.0, 100.0], vg=100.0, scenes=scenes)
    cons = C.consensus_items([c1, c2, c3], arms=("R0",))
    d = C.contrast_consensus(cons, c1, "R0", B_TEST)
    assert d["point"] == pytest.approx(0.0 - np.median([40.0, 30.0, 0.0, 50.0, 30.0, 0.0])) and d["hi"] < 0 and d["n"] == 6


# ------------------------------------------------------------------------------------------------------------------------------ labels (7.1, 7.2)
@pytest.mark.parametrize("lo, hi, pt, want", [
    (-5.0, -3.0, -4.0, "SUPPORTED"),
    (-1.5, -0.5, -1.0, "SUPPORTED"),                                                           # U < 0 and L > -2.0 both hold: SUPPORTED has precedence (the first scorer's order)
    (-1.5, -0.5, -0.9, "SUPPORTED below the 1-point threshold of `docs/LOW_RING.md` 0.9"),
    (-3.0, -1e-12, -1.5, "SUPPORTED"),
    (-3.0, 0.0, -1.0, "INCONCLUSIVE"),                                                         # U = 0 is not < 0
    (-2.0, 1.0, -0.5, "INCONCLUSIVE"),                                                         # L = -2.0 exactly is not > -2.0
    (-1.99, 1.0, -0.5, "NOT SUPPORTED"),
    (0.5, 3.0, 1.5, "NOT SUPPORTED"),
    (-4.0, 2.0, -1.0, "INCONCLUSIVE"),
    (float("nan"), float("nan"), float("nan"), "NOT TESTED"),
])
def test_label_h1_rules(lo, hi, pt, want):
    assert C.label_h1({"lo": lo, "hi": hi, "point": pt}) == want


def test_label_h1_is_the_first_scorers_rule_at_n_200():
    for lo, hi in ((-5, -3), (-1.5, -0.5), (-3, 0.2), (0.2, 3), (-2.0, 0.0), (-1.9, 0.1)):
        lab = "SUPPORTED" if hi < 0 else ("NOT SUPPORTED" if lo > -2.0 else "INCONCLUSIVE")            # frozen_score.hypotheses, N >= 100
        assert C.base_label(C.label_h1({"lo": lo, "hi": hi, "point": (lo + hi) / 2})) == lab


def test_label_upper_for_r6():
    assert C.label_upper({"hi": -0.01}) == "SUPPORTED" and C.label_upper({"hi": 0.0}) == "NOT SHOWN" and C.label_upper({"hi": float("nan")}) == "NOT SHOWN"


def test_label_holm_rules():
    assert C.label_holm(0.049, -1.0) == "SUPPORTED" and C.label_holm(0.05, -1.0) == "NOT SHOWN" and C.label_holm(0.0001, 1.0) == "REVERSED"
    assert C.label_holm(0.0001, 0.0) == "NOT SHOWN" and C.label_holm(0.5, -3.0) == "NOT SHOWN" and C.label_holm(0.0001, -1.0, tested=False) == "NOT TESTED"
    assert C.base_label("SUPPORTED below the 1-point threshold of docs/LOW_RING.md 0.9") == "SUPPORTED" and C.base_label("NOT SHOWN") == "NOT SHOWN"


def _res(**kw):
    base = {"D1": dict(n=1209, n_scenes=200, point=-3.0, lo=-4.0, hi=-2.0, p=0.0002),
            "D2": dict(n=1209, n_scenes=200, point=-2.0, lo=-3.0, hi=-1.0, p=0.001), "D3": dict(n=1209, n_scenes=200, point=-1.0, lo=-2.0, hi=-0.1, p=0.01),
            "D4": dict(n=54, n_changed_found=54, n_changed_scenes=40, n_scenes=40, point=-50.0, lo=-60.0, hi=-30.0, p=0.0004), "D5": dict(n=200, n_scenes=200, point=-2.0, lo=-3.0, hi=-1.0, p=0.02),
            "D6": dict(n=1209, n_scenes=200, point=-0.3, lo=-1.0, hi=0.5, p=0.5), "D9": dict(n=1209, n_scenes=200, point=-0.5, lo=-1.0, hi=-0.1, p=0.03)}
    for k, v in kw.items():
        base[k] = {**base[k], **v} if isinstance(v, dict) else v
    return {k: v for k, v in base.items() if v is not None}


def test_hypotheses_labels_and_holm_adjustment_by_hand():
    h = C.evaluate_hypotheses(_res(), 200)
    assert h["H1"]["label"] == "SUPPORTED" and h["R6"]["label"] == "SUPPORTED" and h["N_scenes"] == 200
    adj = {"HA3": 0.0004 * 5, "HA1": 0.001 * 4, "HA2": 0.01 * 3, "HA4": 0.02 * 2, "HA5": 0.5}                       # sorted by p, multiplied by (m - rank), running maximum
    for k, v in adj.items():
        assert h[k]["p_holm"] == pytest.approx(v, rel=1e-12)
    assert [h[k]["label"] for k in ("HA1", "HA2", "HA3", "HA4", "HA5")] == ["SUPPORTED", "SUPPORTED", "SUPPORTED", "SUPPORTED", "NOT SHOWN"]
    assert h["H1"]["p"] == 0.0002 and "p_holm" not in h["H1"] and "p_holm" not in h["R6"]                               # H1 and R6 are not in the Holm family


def test_ha3_below_twenty_changed_items_is_not_tested_and_enters_holm_with_p_one():
    r = _res(D1={"p": 0.012}, D2={"p": 0.012}, D3={"p": 0.012}, D5={"p": 0.012}, D6={"p": 0.012})
    r["D4"] = dict(n=19, n_changed_found=19, n_changed_scenes=9, n_scenes=40, point=-50.0, lo=-60.0, hi=-30.0, p=1e-6)
    h = C.evaluate_hypotheses(r, 200)
    assert h["HA3"]["label"] == "NOT TESTED" and h["HA3"]["p_used"] == 1.0 and h["HA3"]["n_changed_found"] == 19
    for k in ("HA1", "HA2", "HA4", "HA5"):
        assert h[k]["p_holm"] == pytest.approx(0.06) and h[k]["label"] == "NOT SHOWN"        # family of five: 5 x 0.012; a family of four would give 0.048 and SUPPORTED
    r["D4"]["n_changed_found"] = 20
    assert C.evaluate_hypotheses(r, 200)["HA3"]["label"] == "SUPPORTED"                      # exactly 20 changed found items: tested


def test_reversed_and_not_computed_contrasts():
    h = C.evaluate_hypotheses(_res(D3={"point": 3.0, "lo": 1.0, "hi": 5.0, "p": 0.0001}), 200)
    assert h["HA2"]["label"] == "REVERSED"
    h = C.evaluate_hypotheses(_res(D5=None), 200)
    assert h["HA4"]["label"] == "NOT TESTED" and h["HA1"]["label"] in ("SUPPORTED", "NOT SHOWN")
    assert h["HA3"]["p_holm"] == pytest.approx(max(FS.holm({"HA1": 0.001, "HA2": 0.01, "HA3": 0.0004, "HA4": 1.0, "HA5": 0.5})["HA3"], 0.0))
    h = C.evaluate_hypotheses(_res(D1={"lo": -3.0, "hi": 0.5}), 200)
    assert h["H1"]["label"] == "INCONCLUSIVE"


def test_replication_words():
    est = lambda p, lo, hi: {"point": p, "lo": lo, "hi": hi}
    pub = {"hypotheses": {"H1": {"label": "SUPPORTED below the 1-point threshold of docs/LOW_RING.md 0.9", **est(-0.5, -1.0, -0.1)}, "H2": {"label": "SUPPORTED", **est(-3.0, -4.0, -2.0), "p": 0.001, "p_holm": 0.004},
                          "H3a": {"label": "NOT SHOWN", **est(0.10, 0.05, 0.15)}, "H4": {"label": "NOT TESTED"}}}
    first = {"hypotheses": {"H1": {"label": "SUPPORTED", **est(-5.0, -6.7, -3.2)}, "H2": {"label": "NOT SHOWN", **est(-0.5, -4.0, 3.0)}, "H3a": {"label": "SUPPORTED", **est(0.5, 0.45, 0.55)}, "H4": {"label": "NOT TESTED"},
                            "H5": {"label": "SUPPORTED", **est(-13.0, -23.0, -1.5)}}}
    r = C.replication(pub, first)
    assert (r["R1"]["label_comparison"], r["R1"]["word"]) == ("SAME LABEL", "SAME LABEL, ESTIMATES DIFFER")                 # same label, the interval of the difference [2.69, 6.31] excludes 0
    assert r["R1"]["difference"]["point"] == pytest.approx(4.5) and r["R1"]["difference"]["se"] == pytest.approx(np.sqrt((0.9 / 2 / 1.96) ** 2 + (3.5 / 2 / 1.96) ** 2))
    assert r["R1"]["difference"]["lo"] == pytest.approx(4.5 - 1.96 * r["R1"]["difference"]["se"]) and r["R1"]["first_test"]["lo"] == -6.7 and r["R1"]["lo"] == -1.0
    assert (r["R2"]["label_comparison"], r["R2"]["word"]) == ("DIFFERENT LABEL", "LABELS DIFFER, ESTIMATES CONSISTENT") and r["R2"]["p_holm"] == 0.004     # the interval of the difference includes 0
    assert (r["R3"]["label_comparison"], r["R3"]["word"]) == ("DIFFERENT LABEL", "NOT REPLICATED")                          # labels differ and the interval excludes 0
    assert r["R4"]["label_comparison"] == "SAME LABEL" and r["R4"]["word"] is None and r["R4"]["difference"] is None
    assert r["R5"]["replicated"] is None and r["R5"]["label"] == "NOT TESTED" and r["R5"]["word"] is None
    rr = C.replication({"hypotheses": {"H1": {"label": "SUPPORTED", **est(-4.0, -6.0, -2.0)}}}, first)["R1"]
    assert rr["word"] == "REPLICATED" and rr["replicated"] is True and rr["difference"]["includes_0"] is True
    edge = C.replication({"hypotheses": {"H1": {"label": "SUPPORTED", **est(-5.0 + 1.96 * np.sqrt(2) * 0.0, -6.0, -4.0)}}}, {"hypotheses": {"H1": {"label": "SUPPORTED", **est(-5.0, -6.0, -4.0)}}})["R1"]
    assert edge["difference"]["point"] == 0.0 and edge["word"] == "REPLICATED"


# ------------------------------------------------------------------------------------------------------------------------------ harm flags (7.3)
def fake_joined(name, n_sc=10, errs=None, plate_errs=None, chg=None):
    """A root with `n_sc` scenes of two scored items each (a small one of 10 mL and a big one of 100 mL).  errs[arm] = (e_small, e_big): the signed percent error of that arm's volume (so the strict error is |e|);
    arms not named take R0's.  plate_errs[arm] = the plate error (percent, the same on every plate).  chg[arm] = (changed_small, changed_big)."""
    errs = dict(errs or {})
    errs.setdefault("R0", (10.0, 10.0))
    plate_errs = dict(plate_errs or {})
    plate_errs.setdefault("R0", 10.0)
    chg = dict(chg or {})
    scenes = [f"{name}{k:02d}" for k in range(n_sc)]
    vg = np.tile([10.0, 100.0], n_sc)
    items = pd.DataFrame({"scene": np.repeat(scenes, 2), "gid": np.tile([0, 1], n_sc), "V_g": vg, "family": "f", "found": 1})
    for arm in C.ARM_ORDER:
        e = np.tile(errs.get(arm, errs["R0"]), n_sc)
        items[f"V_{arm}"] = vg * (1 + e / 100.0)
    for arm in C.CAP_ARMS:
        items[f"chg_{arm}"] = np.tile(chg.get(arm, (False, False)), n_sc).astype(bool)
    pl = pd.DataFrame({"scene": scenes, "true_total": 110.0})
    for arm in C.ARM_ORDER:
        e = plate_errs.get(arm, plate_errs["R0"])
        pl[f"E_{arm}"], pl[f"S_{arm}"], pl[f"T_{arm}"] = abs(e), e, 110.0 * (1 + e / 100.0)
    return C.Joined(name, items, None, pl, {})


def flagged(main, nom=None):
    roles = {"main": main}
    if nom is not None:
        roles["sensor_nom"] = nom
    return C.evaluate_flags(C.Ctx(roles, B=B_TEST))


def test_no_flag_when_an_arm_equals_r0_and_flag_conditions_are_strict():
    f = flagged(fake_joined("m"), fake_joined("n"))
    for arm in C.FLAG_ARMS:
        assert f[arm]["flagged"] == [] and f[arm][1]["lo"] == 0.0 and f[arm][1]["holds"] is False        # L = 0 is not > 0


def test_flag_1_median_strict_item_error_on_main():
    main = fake_joined("m", errs={"T2_C1": (30.0, 30.0)})
    f = flagged(main, fake_joined("n"))
    assert f["T2_C1"]["flagged"] == [1, 3] and f["C1"]["flagged"] == [] and f["C2"]["flagged"] == []     # worse everywhere: the big items are worse as well; plates equal


def test_flag_2_is_the_root_v3b_nom_only():
    f = flagged(fake_joined("m"), fake_joined("n", errs={"C1": (20.0, 20.0)}))
    assert f["C1"]["flagged"] == [2] and f["T2_C1"]["flagged"] == [] and f["C1"][2]["evaluated"]


def test_flag_3_is_the_items_of_80_ml_and_above_only():
    main = fake_joined("m", errs={"R0": (30.0, 10.0), "C2": (5.0, 20.0)})                           # small items much better, big items worse: the median over all items improves
    f = flagged(main, fake_joined("n"))
    assert f["C2"][1]["holds"] is False and f["C2"][1]["point"] == pytest.approx(-7.5) and f["C2"][3]["holds"] and f["C2"]["flagged"] == [3]
    assert f["C2"][3]["n"] == 10                                                                    # the 10 big items of the 10 scenes


def test_flag_3_edge_of_80_ml_is_in():
    main = fake_joined("m", errs={"C1": (10.0, 20.0)})
    main.items["V_g"] = np.tile([10.0, 80.0], 10)                                                  # the "big" item has exactly 80 mL
    for arm in C.ARM_ORDER:
        main.items[f"V_{arm}"] = main.items["V_g"] * np.tile([1.1, 1.1], 10) if arm != "C1" else main.items["V_g"] * np.tile([1.1, 1.2], 10)
    f = flagged(main, fake_joined("n"))
    assert f["C1"][3]["n"] == 10 and f["C1"][3]["holds"]


def test_flag_4_is_the_per_plate_total_error_only():
    f = flagged(fake_joined("m", plate_errs={"R0": 10.0, "C1": 25.0}), fake_joined("n"))
    assert f["C1"]["flagged"] == [4] and f["C1"][4]["point"] == pytest.approx(15.0)


def test_flag_5_share_of_changed_found_items_more_than_ten_points_worse():
    changed = {"T2_C1": (True, True)}
    base = flagged(fake_joined("m", n_sc=10, errs={"C1": (10.0, 10.0), "T2_C1": (10.0, 10.0)}, chg=changed))["T2_C1"][5]       # 20 changed items, none worse: the flag applies and is not raised
    assert base["holds"] is False and base["applies"] is True and base["n_changed"] == 20

    def make(n_worse, gap, n_sc=10):
        it = fake_joined("m", n_sc=n_sc, errs={"C1": (10.0, 10.0), "T2_C1": (10.0, 10.0)}, chg=changed).items.copy()
        e = np.full(2 * n_sc, 10.0)
        e[:n_worse] = 10.0 + gap
        it["V_T2_C1"] = it["V_g"] * (1 + e / 100.0)
        return C.cap_worse(it, "T2_C1")
    assert make(5, 15.0)["share"] == 0.25 and make(5, 15.0)["holds"] is False                      # exactly a quarter: not MORE than a quarter
    assert make(6, 15.0)["share"] == 0.3 and make(6, 15.0)["holds"] is True and make(6, 15.0)["n_worse10"] == 6 and len(make(6, 15.0)["items"]) == 20
    assert sum(r["worse_by_more_than_10_points"] for r in make(6, 15.0)["items"]) == 6 and {"scene", "gid", "ape_with_cap", "ape_without_cap"} <= set(make(6, 15.0)["items"][0])
    assert make(20, 10.0)["n_worse10"] == 0 and make(20, 10.0)["holds"] is False                    # exactly 10 points worse is not MORE than 10 points worse
    assert make(20, 10.000001)["n_worse10"] == 20 and make(20, 10.000001)["holds"] is True
    few = make(6, 15.0, n_sc=9)                                                                     # 18 changed found items: the flag does not apply, whatever the share
    assert few["applies"] is False and few["holds"] is False and few["n_changed"] == 18 and few["share"] > 0.25


def test_flag_5_is_for_arms_with_the_cap_only_and_needs_twenty_changed_items():
    main = fake_joined("m", n_sc=10, errs={"C1": (10.0, 10.0), "T2_C1": (40.0, 40.0)}, chg={"T2_C1": (True, True)})
    f = flagged(main)
    assert f["T2_C1"][5]["holds"] and f["T2_C1"][5]["applies"] and f["C1"][5] == {"evaluated": False, "applies": False, "holds": False} and 5 in f["T2_C1"]["flagged"]
    assert len(f["T2_C1"][5]["items"]) == 20 and f["T2_C1"][5]["share"] == 1.0
    few = flagged(fake_joined("m", n_sc=4, errs={"C1": (10.0, 10.0), "T2_C1": (40.0, 40.0)}, chg={"T2_C1": (True, True)}))      # 8 changed items < 20
    assert few["T2_C1"][5]["applies"] is False and few["T2_C1"][5]["holds"] is False and few["T2_C1"][5]["evaluated"] is True and 5 not in few["T2_C1"]["flagged"]
    none_changed = flagged(fake_joined("m", n_sc=4, errs={"T2_C1": (40.0, 40.0)}))
    assert none_changed["T2_C1"][5]["holds"] is False and none_changed["T2_C1"][5]["n_changed"] == 0


def test_flag_2_without_the_v3b_nom_replay_is_not_evaluated_and_counts_as_raised_for_every_arm():
    """8.4 (DECISIONS_3 item 5, new since milestone 1): the replay of v3b_nom is missing -> flag 2 cannot be evaluated and counts as RAISED for every arm."""
    f = flagged(fake_joined("m"))
    for arm in C.FLAG_ARMS:
        assert f[arm][2]["evaluated"] is False and f[arm][2]["holds"] is True and "counts as raised" in f[arm][2]["reason"] and 2 in f[arm]["flagged"]


# ------------------------------------------------------------------------------------------------------------------------------ what ships (7.4)
def flags_of(**kw):
    """{arm: {"flagged": [...]}} from e.g. T2_C1=[3], C1=[]."""
    return {a: {"flagged": list(kw.get(a, []))} for a in C.FLAG_ARMS}


def hyp_of(**labels):
    d = {k: {"label": "NOT SHOWN"} for k in ("HA1", "HA2", "HA3", "HA4", "HA5")}
    d.update({k: {"label": v} for k, v in labels.items()})
    return d


MEDS = {"C1": 15.0, "C2": 14.0}


def test_ship_frozen_2_needs_h1_supported_and_no_flag_of_t2_c1():
    s = C.ship_decision("SUPPORTED", flags_of(), hyp_of(), MEDS)
    assert s["ships"] == "FROZEN-2" and s["arm"] == "T2_C1"
    s = C.ship_decision("SUPPORTED below the 1-point threshold", flags_of(), hyp_of(), MEDS)
    assert s["ships"] == "FROZEN-2"                                                                # the sentence does not change the label
    for flag in (1, 2, 3, 4, 5):
        s = C.ship_decision("SUPPORTED", flags_of(T2_C1=[flag]), hyp_of(), MEDS)
        assert s["ships"] == "FROZEN-1" and s["t2_c1_flags"] == [flag]                            # a single flag of T2(C1) sends the decision to the component rule (here none is admitted)


@pytest.mark.parametrize("h1", ["NOT SUPPORTED", "INCONCLUSIVE"])
def test_ship_component_rule_when_h1_is_anything_else(h1):
    assert C.ship_decision(h1, flags_of(), hyp_of(), MEDS)["ships"] == "FROZEN-1"                  # no component admitted
    s = C.ship_decision(h1, flags_of(), hyp_of(HA1="SUPPORTED"), MEDS)
    assert s["ships"] == "chain with C1" and s["admitted"] == {"C1": True, "C2": False}
    s = C.ship_decision(h1, flags_of(), hyp_of(HA2="SUPPORTED"), MEDS)
    assert s["ships"] == "chain with C2" and s["admitted"] == {"C1": False, "C2": True}


def test_ship_component_rule_lower_median_wins_and_an_exact_tie_goes_to_c1():
    h = hyp_of(HA1="SUPPORTED", HA2="SUPPORTED")
    assert C.ship_decision("INCONCLUSIVE", flags_of(), h, {"C1": 15.0, "C2": 14.0})["arm"] == "C2"
    assert C.ship_decision("INCONCLUSIVE", flags_of(), h, {"C1": 14.0, "C2": 15.0})["arm"] == "C1"
    assert C.ship_decision("INCONCLUSIVE", flags_of(), h, {"C1": 14.0, "C2": 14.0})["arm"] == "C1"       # exact tie: C1
    assert C.ship_decision("INCONCLUSIVE", flags_of(), h, {"C1": 14.0, "C2": 14.0 - 1e-12})["arm"] == "C2"


def test_ship_component_is_not_admitted_with_any_of_the_flags_1_to_4_but_flag_5_is_not_among_them():
    h = hyp_of(HA1="SUPPORTED", HA2="SUPPORTED")
    for flag in (1, 2, 3, 4):
        s = C.ship_decision("NOT SUPPORTED", flags_of(C1=[flag]), h, {"C1": 10.0, "C2": 14.0})
        assert s["admitted"] == {"C1": False, "C2": True} and s["arm"] == "C2"
    s = C.ship_decision("NOT SUPPORTED", flags_of(C1=[5]), h, {"C1": 10.0, "C2": 14.0})
    assert s["admitted"]["C1"] and s["arm"] == "C1"                                              # flag 5 concerns arms with the cap only
    s = C.ship_decision("NOT SUPPORTED", flags_of(C1=[1], C2=[4]), h, MEDS)
    assert s["ships"] == "FROZEN-1"
    s = C.ship_decision("NOT SUPPORTED", flags_of(), hyp_of(HA1="REVERSED", HA2="NOT TESTED"), MEDS)
    assert s["ships"] == "FROZEN-1"                                                              # admitted needs SUPPORTED, not REVERSED or NOT TESTED
    s = C.ship_decision("NOT SUPPORTED", flags_of(T2_C1=[1]), hyp_of(HA1="SUPPORTED"), MEDS)
    assert s["ships"] == "chain with C1"                                                         # flags of T2(C1) do not exclude a component


def d6t_of(lo, hi):
    return {"point": (lo + hi) / 2, "lo": lo, "hi": hi}


def test_three_captures_follow_7_4_with_the_d6t_of_the_arm_that_ships():
    f, ok = flags_of(), {"T2_C1": d6t_of(-2.0, 1.0), "R0": d6t_of(-2.0, 1.0)}
    fz2 = lambda ha5, d6t: C.ship_decision("SUPPORTED", f, hyp_of(HA5=ha5), MEDS, d6t)
    assert fz2("SUPPORTED", ok)["three_captures_recommended"] is True and fz2("SUPPORTED", ok)["three_captures"]["arm"] == "T2_C1" and fz2("SUPPORTED", ok)["three_captures"]["test"] == "HA5"
    assert fz2("SUPPORTED", {**ok, "T2_C1": d6t_of(0.0, 3.0)})["three_captures_recommended"] is True          # lo = 0: the interval does not lie wholly above 0
    assert fz2("SUPPORTED", {**ok, "T2_C1": d6t_of(0.01, 3.0)})["three_captures_recommended"] is False        # wholly above 0
    for lab in ("NOT SHOWN", "REVERSED", "NOT TESTED"):
        assert fz2(lab, ok)["three_captures_recommended"] is False
    assert fz2("SUPPORTED", None)["three_captures_recommended"] is False and fz2("SUPPORTED", {"T2_C1": None, "R0": None})["three_captures"]["reason"] == "D6t is not available"
    assert fz2("SUPPORTED", {**ok, "R0": d6t_of(5.0, 6.0)})["three_captures_recommended"] is True            # the D6t of R0 is not read when FROZEN-2 ships
    fz1 = lambda r6, d6t: C.ship_decision("NOT SUPPORTED", f, {**hyp_of(), "R6": {"label": r6}}, MEDS, d6t)
    assert fz1("SUPPORTED", ok)["ships"] == "FROZEN-1" and fz1("SUPPORTED", ok)["three_captures"]["arm"] == "R0" and fz1("SUPPORTED", ok)["three_captures_recommended"] is True
    assert fz1("SUPPORTED", {**ok, "R0": d6t_of(0.5, 2.0)})["three_captures_recommended"] is False and fz1("NOT SHOWN", ok)["three_captures_recommended"] is False
    assert fz1("SUPPORTED", {**ok, "T2_C1": d6t_of(5.0, 6.0)})["three_captures_recommended"] is True           # X = T2(C1) is not read when FROZEN-1 ships
    comp = C.ship_decision("NOT SUPPORTED", f, {**hyp_of(HA1="SUPPORTED"), "R6": {"label": "SUPPORTED"}}, MEDS, ok)
    assert comp["ships"] == "chain with C1" and comp["three_captures_recommended"] is False and "no test" in comp["three_captures"]["reason"]
    nd = C.ship_decision("NOT TESTED", f, {**hyp_of(HA5="SUPPORTED"), "R6": {"label": "SUPPORTED"}}, MEDS, ok)                 # H1 NOT TESTED: R6 and D6t of R0 decide, as when FROZEN-1 ships
    assert nd["ships"] == "not decided" and nd["three_captures"]["arm"] == "R0" and nd["three_captures"]["test"] == "R6" and nd["three_captures_recommended"] is True
    assert C.ship_decision("NOT TESTED", f, {**hyp_of(), "R6": {"label": "SUPPORTED"}}, MEDS, {**ok, "R0": d6t_of(0.5, 2.0)})["three_captures_recommended"] is False


# ------------------------------------------------------------------------------------------------------------------------------ development rows: the same code against numbers that other code already published
RES = ROOT / "results"
STAGE2, THIN = RES / "fullplates" / "stage2", RES / "fullplates" / "thin"
DEV = {"main": ("confirm/main", "tv_rows_s1_main.csv", "ip"), "v3b_nom": ("confirm/v3b_nom", "tv_rows_s1_v3b.csv", "v3b"), "val": ("frozen/val", "tv_rows_val.csv", "val")}
dev_data = pytest.mark.skipif(not all((RES / d[0] / "rows_items.csv").exists() and (STAGE2 / d[1]).exists() for d in DEV.values()) or not PRIOR_PATH.exists(),
                              reason="the development rows of the first sealed set and of the validation plates are not in this checkout")


@pytest.fixture(scope="module")
def dev(prior):
    out = {}
    for root, (rdir, tvf, _) in DEV.items():
        items = C.typed_items(C._read_str(RES / rdir / "rows_items.csv"))
        scenes = C.typed_scenes(C._read_str(RES / rdir / "rows_scenes.csv"))
        tv = C.typed_replay(C._read_str(STAGE2 / tvf))
        pub = json.loads((RES / rdir / "summary.json").read_text())
        j1 = C.stage1_join(root, items, scenes, tv)
        out[root] = {"j1": j1, "j2": C.stage2_arms(j1, prior), "pub": pub, "rec": C.identity_record(j1, pub)}
    return out


def _cmp(mine: dict, ref_row, tol=1e-9):
    """(numbers compared, worst absolute difference) of the values in `mine` against the same-named columns of a published row; two NaN count as equal."""
    worst, n = 0.0, 0
    for k, v in mine.items():
        r = float(ref_row[k])
        if np.isnan(v) and np.isnan(r):
            continue
        d = abs(float(v) - r)
        assert d <= tol, (k, v, r)
        worst, n = max(worst, d), n + 1
    return n, worst


def _units(root, items):
    hold = [l.strip() for l in (RES / "frozen2" / "hold_families.txt").read_text().splitlines() if l.strip()]
    isb = items["family"].isin(hold).to_numpy(bool)
    if root == "val":
        return {"VAL": (np.ones(len(items), bool), "VAL", STAGE2 / "cells2.csv")}
    return {f"FIT_{root}": (~isb, f"FIT_{root}", STAGE2 / "cells2.csv"), f"HOLD_{root}": (isb, f"HOLD_{root}", STAGE2 / "hold2_cells.csv")}


@dev_data
@pytest.mark.parametrize("root", list(DEV))
def test_stage1_passes_where_stage_2_of_the_development_says_it_passed(dev, root):
    idr = json.loads((STAGE2 / "identity2.json").read_text())["roots"][root]
    rec = dev[root]["rec"]
    assert rec["passed"] == idr["passed"] and rec["plates"] == idr["plates"] and rec["plates_failing"] == idr["plates_left_out"] == 0
    assert rec["item_checks"]["found_items"] == idr["point1"]["found_items"] and rec["item_checks"]["v_stock_equals_v_hat"] == idr["point1"]["v_stock_equals_v_hat"]
    assert rec["facts"]["a1_rows"] == idr["a1"]["rows"]
    assert rec["r0_median"]["abs_diff"] <= 1e-9 and rec["r0_signed_median_found"]["abs_diff"] <= 1e-9 and rec["r0_plate_total_median"]["abs_diff"] <= 1e-9


@dev_data
@pytest.mark.parametrize("root", list(DEV))
def test_arms_r0_cv_c2_c1_reproduce_the_development_cells(dev, root):
    items = dev[root]["j2"].items
    total = 0
    for unit, (sel, tag, path) in _units(root, items).items():
        ref = pd.read_csv(path)
        sub = items[sel]
        f = sub["found"].to_numpy(int) == 1
        for arm in C.BASE_ARM_IDS:
            r = ref[(ref["unit"] == tag) & (ref["arm"] == arm)]
            assert len(r) == 1
            ape, sg = C.ape_col(sub, arm), C.signed_col(sub, arm)
            mine = {"n": len(sub), "n_found": int(f.sum()), "median_ape": np.median(ape), "median_signed": np.median(sg[f]), "mean_ape": np.mean(ape), "p90_ape": np.percentile(ape, 90), "share_ape_le_10": np.mean(ape <= 10)}
            n, _ = _cmp(mine, r.iloc[0])
            total += n
    assert total == 7 * 4 * (1 if root == "val" else 2)


@dev_data
@pytest.mark.parametrize("root", list(DEV))
def test_arms_t2_c1_and_t2_c2_reproduce_the_stage_4_cells(dev, root):
    items = dev[root]["j2"].items
    cell = "K/" + DEV[root][2]
    total = 0
    for unit, (sel, tag, _) in _units(root, items).items():
        ref = pd.read_csv(THIN / ("cells4.csv" if unit.startswith(("FIT", "VAL")) else "hold4_cells.csv"))
        sub = items[sel]
        f = sub["found"].to_numpy(int) == 1
        for arm, base in (("T2_C1", "C1"), ("T2_C2", "C2")):
            r = ref[(ref["arm"] == arm) & (ref["base"] == base) & (ref["cell"] == cell)]
            if not len(r):
                assert unit.startswith("HOLD") and root == "val"
                continue
            ape, apeb, sg = C.ape_col(sub, arm), C.ape_col(sub, base), C.signed_col(sub, arm)
            ch = sub[f"chg_{arm}"].to_numpy(bool)
            mine = {"n": len(sub), "n_found": int(f.sum()), "n_affected": int(ch.sum()), "med_t": np.median(ape), "med_x": np.median(apeb), "mean_t": np.mean(ape), "p90_t": np.percentile(ape, 90), "signed_t": np.median(sg[f]),
                    "aff_med_x": np.median(apeb[ch]) if ch.any() else np.nan, "aff_med_t": np.median(ape[ch]) if ch.any() else np.nan, "n_worse10": int(((ape - apeb) > C.WORSE_PP + C.TOL)[ch].sum())}
            n, _ = _cmp(mine, r.iloc[0])
            total += n
            assert C.cap_worse(sub, arm)["n_worse10"] == mine["n_worse10"] and C.cap_worse(sub, arm)["n_changed"] == mine["n_affected"]
    assert total >= 11 * 2 * (1 if root == "val" else 2) - 6          # the aff_* columns are NaN where nothing is affected


@dev_data
@pytest.mark.parametrize("root", ["main", "v3b_nom"])
def test_plate_totals_reproduce_hold2_plate_totals(dev, root):
    ref = pd.read_csv(STAGE2 / "hold2_plate_totals.csv")
    ref = ref[ref["root"] == root].set_index("scene").sort_index()
    pl = dev[root]["j2"].plates.set_index("scene").sort_index()
    assert list(pl.index) == list(ref.index) and len(ref) == 285
    assert (pl["gate_path"] == ref["path"]).all() and (pl["n_scored"] == ref["n_scored"]).all()
    n_extra = dev[root]["j2"].tv.assign(x=~dev[root]["j2"].tv["is_row"]).groupby("scene")["x"].sum().reindex(pl.index).fillna(0).astype(int)
    assert (n_extra == ref["n_extras"]).all()
    worst = 0.0
    for arm in C.BASE_ARM_IDS:
        for mine, col in ((pl[f"T_{arm}"], f"{arm}_v"), (pl[f"E_{arm}"], f"{arm}_ape"), (pl[f"S_{arm}"], f"{arm}_signed"), (pl[f"NR_{arm}"], f"{arm}_extra_v")):
            worst = max(worst, float(np.max(np.abs(mine.to_numpy(float) - ref[col].to_numpy(float)))))
    assert worst <= 1e-9


@dev_data
def test_validation_plate_medians_reproduce_plates2_val(dev):
    ref = pd.read_csv(STAGE2 / "plates2_val.csv")
    ref = ref[ref["group"] == "all"].set_index("arm")
    pl = dev["val"]["j2"].plates
    for arm in C.BASE_ARM_IDS:
        mine = {"n_plates": len(pl), "median_ape": np.median(pl[f"E_{arm}"]), "median_signed": np.median(pl[f"S_{arm}"]), "mean_ape": np.mean(pl[f"E_{arm}"])}
        _cmp(mine, ref.loc[arm])


@dev_data
@pytest.mark.parametrize("root", ["main", "v3b_nom"])
def test_absolute_table_of_r0_equals_the_unchanged_scorers_published_numbers(dev, root):
    pub = dev[root]["pub"]["absolute"]["FROZEN1"]
    j2 = dev[root]["j2"]
    a = C.absolute_items(j2.items, "R0", C.B_DEFAULT)
    for mine, ref in ((a["median_ape"], pub["median_ape"]), (a["median_signed_found"], pub["median_signed_found"]), (C.absolute_plates(j2.plates, "R0", C.B_DEFAULT)["median_ape"], pub["per_scan_volume_ape"])):
        assert [mine["point"], mine["lo"], mine["hi"]] == pytest.approx(ref, abs=1e-9, rel=0)
    assert a["share_le_10"] == pytest.approx(pub["share_ape_le_10"], abs=1e-9) and a["p90_ape"] == pytest.approx(pub["p90_ape"], abs=1e-9)
    assert a["mean_ape_cap100"] == pytest.approx(pub["mean_ape_cap100"], abs=1e-9) and a["missed_share"] == pytest.approx(pub["missed_share_items"], abs=1e-12)


def test_ship_table_has_four_rows_and_reports_what_blocked_a_ship():
    s = C.ship_decision("SUPPORTED", flags_of(), hyp_of(HA3="REVERSED"), MEDS)
    assert s["table_row"] == 2 and s["blocked_by"] == ["HA3 REVERSED"] and s["ships"] == "FROZEN-1"
    assert C.ship_decision("SUPPORTED", flags_of(), hyp_of(HA3="NOT TESTED"), MEDS)["ships"] == "FROZEN-2"            # HA3 NOT TESTED counts as not REVERSED
    assert C.ship_decision("SUPPORTED", flags_of(), hyp_of(HA3="NOT SHOWN"), MEDS)["table_row"] == 1
    flags = flags_of(T2_C1=[2, 5])
    flags["T2_C1"][2] = {"evaluated": False, "holds": True}
    s = C.ship_decision("SUPPORTED", flags, hyp_of(HA1="SUPPORTED"), MEDS)
    assert s["table_row"] == 2 and s["blocked_by"] == ["flag 2 of T2(C1) (cannot be evaluated: counts as raised)", "flag 5 of T2(C1)"] and s["ships"] == "chain with C1" and s["frozen_2_blocked_by"] == s["blocked_by"] if "frozen_2_blocked_by" in s else s["blocked_by"]
    s = C.ship_decision("INCONCLUSIVE", flags_of(), hyp_of(HA2="SUPPORTED"), MEDS)
    assert s["table_row"] == 3 and s["blocked_by"] == ["H1 INCONCLUSIVE"] and s["ships"] == "chain with C2"
    s = C.ship_decision("NOT SUPPORTED", flags_of(C1=[3]), hyp_of(HA1="SUPPORTED"), MEDS)
    assert s["admitted"] == {"C1": False, "C2": False} and "flag 3 of C1" in s["component_reasons"]["C1"] and "HA2 NOT SHOWN" in s["component_reasons"]["C2"]
    s = C.ship_decision("NOT TESTED", flags_of(), hyp_of(HA1="SUPPORTED"), MEDS)
    assert s["table_row"] == 4 and s["ships"] == "not decided" and s["decided"] is False and s["three_captures_recommended"] is False and "not decided" in s["reason"]


def test_every_flag_that_cannot_be_evaluated_counts_as_raised_for_every_arm():
    f = C.evaluate_flags(C.Ctx({}, B=B_TEST, missing={"main": "stage 1 NOT TESTED (5 of 36 plates failed)"}))
    for arm in C.FLAG_ARMS:
        assert all(f[arm][n]["holds"] is True and f[arm][n]["evaluated"] is False for n in (1, 2, 3, 4)) and [n for n in f[arm]["flagged"] if n < 5] == [1, 2, 3, 4]
        assert "stage 1 NOT TESTED" in f[arm][1]["reason"] and "counts as raised" in f[arm][3]["reason"] and "root main was not scored" in f[arm][2]["reason"]
    assert f["T2_C1"][5]["holds"] is True and f["T2_C1"][5]["evaluated"] is False and 5 in f["T2_C1"]["flagged"]
    assert f["C1"][5] == {"evaluated": False, "applies": False, "holds": False} and f["C1"]["flagged"] == [1, 2, 3, 4]
    nobig = fake_joined("m")
    nobig.items["V_g"] = np.tile([10.0, 50.0], 10)                                                  # no scored item of 80 mL and above: F3 has no population
    for arm in C.ARM_ORDER:
        nobig.items[f"V_{arm}"] = nobig.items["V_g"] * 1.1
    g = flagged(nobig, fake_joined("n"))
    assert g["C1"][3]["evaluated"] is False and g["C1"][3]["holds"] is True and 3 in g["C1"]["flagged"] and "counts as raised" in g["C1"][3]["reason"]


def test_flag_3_resamples_all_scenes_skips_empty_draws_and_takes_p_from_the_draws_that_remain():
    main = fake_joined("m", n_sc=10)
    it = main.items
    idx = np.arange(len(it))
    vg = np.where(idx % 2 == 1, np.where(idx < 6, 100.0, 50.0), 10.0)                               # only the first three scenes hold an item of 80 mL and above
    it["V_g"] = vg
    for arm in C.ARM_ORDER:
        it[f"V_{arm}"] = vg * (1 + np.where(idx % 2 == 1, 30.0 if arm == "C1" else 10.0, 10.0) / 100.0)
    f = flagged(main, fake_joined("n"))
    direct = C.boot2_all_scenes(C.ape_col(it, "C1"), C.ape_col(it, "R0"), vg >= 80.0, it["scene"].to_numpy(object), B_TEST, 0)
    assert direct["skipped"] > 0 and direct["n"] == 3
    for k in ("n", "n_scenes", "B_eff", "skipped", "point", "lo", "hi", "p"):
        assert f["C1"][3][k] == direct[k], k
    assert f["C1"][3]["B_eff"] == B_TEST - direct["skipped"]


def test_ha3_needs_twenty_changed_found_items_from_eight_scenes():
    r = _res()
    r["D4"] = dict(n=30, n_changed_found=30, n_changed_scenes=7, n_scenes=40, point=-50.0, lo=-60.0, hi=-30.0, p=1e-6)
    h = C.evaluate_hypotheses(r, 200)
    assert h["HA3"]["label"] == "NOT TESTED" and h["HA3"]["p_used"] == 1.0 and "7 scenes" in h["HA3"]["not_tested_reason"]
    r["D4"]["n_changed_scenes"] = 8
    h = C.evaluate_hypotheses(r, 200)
    assert h["HA3"]["label"] == "SUPPORTED" and h["HA3"]["n_changed_scenes"] == 8


def test_the_holm_rank_and_threshold_of_every_member_are_printed_with_the_label():
    h = C.evaluate_hypotheses(_res(), 200)
    for r, k in enumerate(["HA3", "HA1", "HA2", "HA4", "HA5"]):                                      # by increasing p: 0.0004, 0.001, 0.01, 0.02, 0.5
        assert h[k]["holm_rank"] == r + 1 and h[k]["holm_m"] == 5 and h[k]["holm_threshold"] == pytest.approx(0.05 / (5 - r))
    h = C.evaluate_hypotheses(_res(D2={"p": 0.01}, D3={"p": 0.01}), 200)                              # equal p-values keep the listing order
    assert h["HA1"]["holm_rank"] < h["HA2"]["holm_rank"] and "holm_rank" not in h["H1"]


def test_label_h1_sentence_and_the_h1f_pair():
    assert C.label_h1({"lo": -1.5, "hi": -0.2, "point": -0.8}) == "SUPPORTED below the 1-point threshold of `docs/LOW_RING.md` 0.9"
    assert C.label_h1({"lo": -3, "hi": -2, "point": -2.5}) == "SUPPORTED" and C.label_h1({"lo": -1.0, "hi": 0.5, "point": -0.3}) == "NOT SUPPORTED" and C.label_h1({"lo": -3.0, "hi": 0.5, "point": -1.0}) == "INCONCLUSIVE"
    head = "On new plates of the 135 food meshes of the first sealed set the change lowers the median item error ([-4.00, -2.00])"
    h1 = {"label": "SUPPORTED", "lo": -4.0, "hi": -2.0}
    p1 = C.h1_pair(h1, {"label": "SUPPORTED-F", "lo": -6.0, "hi": -1.0})
    assert p1["line"] == "families as units: [-6.00, -1.00], H1-F: SUPPORTED-F" and p1["disagree_about_0"] is False
    assert p1["sentence"] == head + "; the interval that treats the families that hold at least one scored item (at most 27) as the unit also excludes 0 ([-6.00, -1.00])."
    p2 = C.h1_pair(h1, {"label": "NOT SHOWN-F", "lo": -6.0, "hi": 1.0})
    assert p2["sentence"] == head + ". Whether it carries over to food families outside these 27 is not shown: with families as the unit the interval is [-6.00, 1.00] and does not lie wholly below 0." and p2["disagree_about_0"] is True
    p2b = C.h1_pair(h1, {"label": "NOT SHOWN-F", "lo": 0.5, "hi": 3.0})                                 # the family interval lies wholly above 0: it does not include 0, it does not lie wholly below 0
    assert p2b["sentence"].endswith("with families as the unit the interval is [0.50, 3.00] and does not lie wholly below 0.") and p2b["disagree_about_0"] is True
    p3 = C.h1_pair({"label": "INCONCLUSIVE", "lo": -4.0, "hi": 1.0}, {"label": "NOT SHOWN-F", "lo": -6.0, "hi": 1.0})
    assert p3["sentence"] is None and p3["line"].endswith("NOT SHOWN-F")


@pytest.mark.parametrize("n_clusters", [27, 7])
def test_h1f_draws_in_chunks_equal_the_plain_algorithm_for_every_chunk_size(n_clusters):
    rng = np.random.default_rng(5)
    n = 300
    labels = np.array([f"f{int(k):02d}" for k in rng.integers(0, n_clusters, n)], dtype=object)
    x, y = np.round(rng.gamma(2.0, 8.0, n), 1), np.round(rng.gamma(2.0, 9.0, n), 1)                  # ties on purpose
    ref = C.boot2_seeded(x, y, labels, np.median, 1500, 0)
    for chunk in (1, 64, 1500, 4096):
        got = C.boot2_clusters(x, y, labels, 1500, 0, chunk)
        assert (got["point"], got["lo"], got["hi"], got["p"]) == (ref["point"], ref["lo"], ref["hi"], ref["p"]) == tuple(FS.boot2(x, y, labels, np.median, 1500)[k] for k in ("point", "lo", "hi", "p")) and got["n_clusters"] == len(set(labels)) and got["B"] == 1500


@dev_data
@pytest.mark.parametrize("root", ["main", "v3b_nom", "val"])
def test_r0_from_the_published_volume_is_bitwise_the_earlier_r0_on_the_development_rows(dev, root):
    j1, rec = dev[root]["j1"], dev[root]["rec"]
    it, tv = j1.items, j1.tv
    found = it["found"].to_numpy(int) == 1
    old = np.where(it["served"].to_numpy(bool), it["v_stock"].to_numpy(float), np.where(found, it["V_hat"].to_numpy(float), 0.0))      # the earlier definition: the replay's v_stock where the item was served
    assert np.array_equal(it["V_R0"].to_numpy(float), old)
    served = tv["served"].to_numpy(bool)
    assert np.array_equal(tv.loc[served, "r0v"].to_numpy(float), tv.loc[served, "v_stock"].to_numpy(float))
    old_total = tv.assign(_v=np.where(tv["served"], tv["v_stock"], 0.0)).groupby("scene")["_v"].sum().reindex(j1.plates["scene"]).fillna(0.0).to_numpy(float) + j1.plates["residual"].to_numpy(float)
    assert np.array_equal(old_total, j1.plates["T_R0"].to_numpy(float))
    assert rec["r0_median"]["equal"] and rec["r0_median"]["abs_diff"] <= 1e-9


# ------------------------------------------------------------------------------------------------------------------------------ DECISIONS_13 d, e, f (the last worker's list)
def test_a_plate_with_no_replay_row_or_with_rows_that_disagree_about_the_gate_path_is_in_no_stratum_and_counted(prior):
    (items, scenes, tv), _ = basic_plates(prior)
    j0 = C.stage1_join("syn", items, scenes, tv)
    assert j0.items["gate_path"].tolist() == ["plane", "plane", "plane", "carve", "none", "none"]               # the missed item of p1 (third) is in the stratum of its plate; the crashed plate p3 has no replay row
    tv2 = tv.copy()
    tv2.loc[tv2.index[tv2["scene"] == "p1"][0], "gate_path"] = "carve"                                          # p1: rows on carve, plane, plane: they disagree (this was a refusal)
    j = C.stage1_join("syn", items, scenes, tv2)
    assert j.plates.set_index("scene")["gate_path"].to_dict() == {"p1": "disagree", "p2": "carve", "p3": "none"} and (C.GP_NONE, C.GP_DISAGREE) == ("none", "disagree")
    assert j.facts["gate_paths_by_plate"] == {"disagree": 1, "carve": 1, "none": 1} and j.items["gate_path"].tolist() == ["disagree"] * 3 + ["carve"] + ["none"] * 2
    n = C.no_stratum_counts(j.items, j.plates)
    assert n == {"n_plates": 2, "plates_without_replay_row": 1, "plates_with_disagreeing_rows": 1, "plates_on_another_path": 0, "n_plates_in_strata": 1, "n_scored_items": 5}
    n = C.no_stratum_counts(pd.DataFrame({"gate_path": ["carve", "other", "none", "plane", "disagree"]}), pd.DataFrame({"gate_path": ["carve", "plane", "none", "disagree", "other", "other"]}))
    assert n == {"n_plates": 4, "plates_without_replay_row": 1, "plates_with_disagreeing_rows": 1, "plates_on_another_path": 2, "n_plates_in_strata": 2, "n_scored_items": 3}


def test_flag_5_with_no_changed_found_item_has_no_share_and_is_not_raised_and_d4_and_ha3_say_not_defined():
    main = fake_joined("m", n_sc=10, errs={"C1": (10.0, 10.0), "T2_C1": (40.0, 40.0)})                       # no item is changed by the cap
    d = flagged(main)["T2_C1"][5]
    assert d["n_changed"] == 0 and d["share"] is None and d["applies"] is False and d["holds"] is False and d["items"] == [] and "not defined" in d["reason"] and 5 not in flagged(main)["T2_C1"]["flagged"]
    assert C._clean(d)["share"] is None and "reason" not in C.cap_worse(fake_joined("m", n_sc=10, errs={"C1": (10.0, 10.0), "T2_C1": (40.0, 40.0)}, chg={"T2_C1": (True, True)}).items, "T2_C1")      # null in the summary; the note only where the share is not defined
    d4 = C.contrast_changed(main.items, "T2_C1", "C1", B=B_TEST)
    assert d4["n_changed_found"] == 0 and d4["median_of_item_diffs"] is None and d4["share_improved"] is None and d4["share_worse"] is None
    c = C._clean(d4)
    assert c["point"] is None and c["lo"] is None and c["hi"] is None and c["p"] is None and c["share_worse"] is None
    ha3 = C.evaluate_hypotheses(_res(D4=d4), 200)["HA3"]
    assert ha3["label"] == "NOT TESTED" and ha3["tested"] is False and ha3["n_changed_found"] == 0 and all(C._clean(ha3)[k] is None for k in ("point", "lo", "hi", "p"))


def test_the_reasons_that_blocked_a_ship_are_a_code_and_a_reason_in_separate_fields():
    s = C.ship_decision("SUPPORTED", flags_of(), hyp_of(HA3="REVERSED"), MEDS)
    assert s["blocked_by_codes"] == ["HA3"] and len(s["blocked_by_reasons"]) == 1 and "REVERSED" in s["blocked_by_reasons"][0] and s["blocked_by"] == ["HA3 REVERSED"]
    flags = flags_of(T2_C1=[2, 5])
    flags["T2_C1"][2] = {"evaluated": False, "holds": True}
    s = C.ship_decision("SUPPORTED", flags, hyp_of(HA1="SUPPORTED"), MEDS)
    assert s["blocked_by_codes"] == ["F2 of T2(C1)", "F5 of T2(C1)"] and "cannot be evaluated" in s["blocked_by_reasons"][0] and s["blocked_by_reasons"][1] == next(fl["text"] for fl in C.FLAGS if fl["n"] == 5)
    assert s["blocked_by"] == ["flag 2 of T2(C1) (cannot be evaluated: counts as raised)", "flag 5 of T2(C1)"] and s["component_codes"] == {"C1": [], "C2": ["HA2"]}
    s = C.ship_decision("INCONCLUSIVE", flags_of(), hyp_of(HA2="SUPPORTED"), MEDS)
    assert s["blocked_by_codes"] == ["H1"] and s["blocked_by_reasons"] == ["INCONCLUSIVE"] and s["blocked_by"] == ["H1 INCONCLUSIVE"]
    s = C.ship_decision("NOT TESTED", flags_of(), hyp_of(HA1="SUPPORTED"), MEDS)
    assert s["blocked_by_codes"] == ["H1"] and s["blocked_by_reasons"] == ["NOT TESTED"] and "component_codes" not in s
    s = C.ship_decision("NOT SUPPORTED", flags_of(C1=[3]), hyp_of(HA1="SUPPORTED"), MEDS)
    assert s["component_codes"] == {"C1": ["F3 of C1"], "C2": ["HA2"]} and s["blocked_by_codes"] == ["H1"]
    s = C.ship_decision("SUPPORTED", flags_of(), hyp_of(), MEDS)
    assert s["blocked_by"] == [] and s["blocked_by_codes"] == [] and s["blocked_by_reasons"] == [] and C.fmt_blocked(s) == ""
    assert C.fmt_blocked({"blocked_by_codes": ["F2 of T2(C1)", "HA3"], "blocked_by_reasons": ["a, b", "REVERSED"]}) == "; blocked by: F2 of T2(C1) (a, b); HA3 (REVERSED)"
