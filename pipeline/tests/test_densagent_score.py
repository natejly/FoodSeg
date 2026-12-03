"""Toy-data unit tests for eval/densagent_score.py and eval/densagent_packets.py (no real data)."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import densagent_packets as pk  # noqa: E402
from eval import densagent_score as sc  # noqa: E402


def recs():
    return [dict(key=f"k{i}", cat=f"c{i % 3}", w=100.0 + i, V=100.0, carved=110.0, fp=20, hh=30, kcal=200.0 + i, fndds=str(1000 + i), noise=(i == 5)) for i in range(9)]


E1 = SimpleNamespace(name_ok=lambda r, n: n == "apple")
N = SimpleNamespace(fndds_by_code=lambda c: {"kcal": 100.0} if int(c) >= 1000 else None)


def test_parse_answer_variants():
    a = sc.parse_answer('text ```json\n{"name":"apple","fndds_code":"1000","bulk_density_g_ml":{"estimate":0.8,"low":0.6,"high":1.0},"kcal_per_100g":52}\n```')
    assert a["d"] == 0.8 and a["lo"] == 0.6 and a["k100"] == 52
    assert sc.parse_answer('{"bulk_density_g_ml":0.5,"kcal_per_100g":10}')["d"] == 0.5
    assert sc.parse_answer("no json") is None
    assert sc.parse_answer('{"bulk_density_g_ml":{"estimate":-1},"kcal_per_100g":10}') is None
    assert sc.parse_answer('{"bulk_density_g_ml":{"estimate":0.5}}') is None


def test_agent_rows_exact_and_fallback():
    R = recs()
    base = {r["key"]: dict(k100_ape=1.0) for r in R}
    ans = {r["key"]: dict(name="apple", code="1000", d=(r["w"] / r["V"]), lo=0.5, hi=1.5, k100=100.0, unchanged=False, mass=r["w"], kcal=r["w"], conf=1, tools=[]) for r in R[:8]}
    ans["k8"] = None
    rows = sc.agent_rows(ans, R, base, E1, N, "gt")
    assert rows["k0"]["d_ape"] < 1e-9 and rows["k0"]["mass_ape_gt"] < 1e-9 and rows["k0"]["name_ok"] == 1.0 and rows["k0"]["code_ok"] == 1.0
    assert rows["k1"]["code_ok"] == 0.0 and rows["k1"]["cover"] == 1.0
    assert abs(rows["k0"]["mass_ape_pipe"] - 10.0) < 1e-9                    # 110 / 100 volume ratio
    assert rows["k8"]["fallback"] is True and rows["k8"]["k100_ape"] == 1.0


def test_bootstrap_and_paired():
    x = np.array([10.0, 12, 8, 30, 9, 11, 10, 13, 9], float)
    cats = [f"c{i % 3}" for i in range(9)]
    m, lo, hi = sc.boot_ci(x, cats, n=200)
    assert lo <= m <= hi and m == np.median(x)
    d, lo, hi, n = sc.paired(x - 5, x, cats, n=200)
    assert abs(d + 5) < 1e-9 and lo <= -5 + 1e-9 and hi >= -5 - 1e-9 and n == 9
    x2 = x.copy()
    x2[0] = np.nan
    assert sc.paired(x2, x, cats, n=50)[3] == 8                               # NaN pairs dropped


def test_calibration_coverage():
    R = recs()
    rows = {r["key"]: dict(cover=float(i < 8), width=0.4 + 0.01 * i, unchanged=float(i % 2)) for i, r in enumerate(R)}
    L = sc.calibration(rows, R)
    assert "coverage" in L[0] and "n=8" in L[0]                               # item k5 is noise: dropped; 8 of 9 valid


def test_table_runs_and_noise_filter():
    R = recs()
    mk = lambda f: {r["key"]: dict(k100_ape=f, d_ape=f, mass_ape_gt=f, mass_ape_pipe=f, kcal_ape_gt=f, kcal_ape_pipe=f, name_ok=1.0, code_ok=1.0) for r in R}   # noqa: E731
    L = sc.table({"ref": mk(10.0), "better": mk(5.0)}, R, "ref", 100)
    txt = "\n".join(L)
    assert "-5.0 [-5.0, -5.0] (9)" in txt and "(n=8)" in txt                  # GT-volume metrics drop the noise item, k100 keeps all 9


def test_packet_ids_opaque_and_task_template():
    ids = {pk.item_id(k, "salt") for k in ("Apple__apple_1", "Apple__apple_2")}
    assert len(ids) == 2 and all(i.startswith("it_") and "pple" not in i for i in ids)
    assert pk.item_id("Apple__apple_1", "a") != pk.item_id("Apple__apple_1", "b")
    t = pk.render_task("geometry.json", False, False)
    assert "No reference tables and no shell" in t and "NOT provided" in t and "bulk_density_g_ml" in t
    json.loads(json.dumps(pk.ANSWER_SCHEMA))
    pg = pk.pipeline_geometry(dict(volume_carved_ml=100.0, volume_envelope_ml=120.0, footprint_cm2=50.0, height_mm=40.0))
    assert set(pg) == {"volume_condition", "measured_volume_ml", "envelope_volume_ml", "footprint_cm2", "height_cm", "footprint_equiv_diameter_cm", "fill_ratio", "envelope_over_measured"}
    assert pg["fill_ratio"] == 0.5
    g = pk.gt_geometry(dict(vol_gt=80.0, extent_cm=[5, 6, 4]), pg)
    assert g["measured_volume_ml"] == 80.0 and g["fill_ratio"] == 0.4 and g["bounding_extent_cm"] == [5, 6, 4]


def test_pick_frames():
    areas = {i: 10 + i for i in range(26)}
    assert pk.pick_frames(areas) == [5, 11, 17, 23, 25]
    assert pk.pick_frames({}) == []
