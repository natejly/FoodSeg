"""Tests of the aggregation of the size supplement of the posereal study (docs/POSE_REALISTIC.md amendment A6 items 7, 8 and 10, gates G6 and G7): the size bins and their closed side, EVERY word of item 8 with its
boundary cases and the premise, the statistics against a plain numpy recomputation, the item table, gate G6 on the committed tier-1 rows with negative controls (a deliberately wrong row must give STOP), gate G7 on
a synthetic copy of the sealed rows, the committed G6 reference against results/par_posereal/items.csv, the CLI.

Run from the repo root:   PYTHONPATH=<repo>:<repo>/pipeline python -m pytest pipeline/tests/test_par_size_agg.py -q -p no:cacheprovider
"""
import csv
import json
import math
from pathlib import Path

import numpy as np
import pytest

from eval import lowring_agg as LA
from eval import par_dual_agg as PD
from eval import par_size_agg as AGG

REPO = Path(__file__).resolve().parents[2]
ITEMS_CSV = REPO / "results" / "par_posereal" / "items.csv"
BOOT = 200                                                     # resamples of the tests (the module's declared value is pinned in a test)


# ------------------------------------------------------------------------------------------------------------- bins (A6 item 7)
def test_the_declared_constants_are_the_ones_of_a6():
    assert (AGG.BOOT, AGG.SEED) == (2000, 0)
    assert AGG.SIZE_EDGES == (10.0, 20.0, 80.0) and AGG.SIZE_LABELS == ("below 10 mL", "10 to 20 mL", "20 to 80 mL", "80 mL and above")
    assert AGG.SMALL_BINS == ("below 10 mL", "10 to 20 mL") and AGG.PREMISE_BIN == "below 10 mL"
    assert (AGG.PERSIST_LO_PCT, AGG.WITHIN_PCT, AGG.REVERSED_HI_PCT) == (10.0, 10.0, -10.0)
    assert AGG.WORDS_SET == "S285" and AGG.WORDS_CAPS == ("T2", "T0")                       # T2 is the capture that ships and is read first
    assert (AGG.W_PERSISTS, AGG.W_WITHIN, AGG.W_REVERSED, AGG.W_UNCLEAR) == ("PERSISTS", "WITHIN 10 %", "REVERSED", "UNCLEAR")
    assert (AGG.W_PLANE, AGG.W_CARVE, AGG.W_NODIFF) == ("PLANE BETTER", "CARVE BETTER", "NO RESOLVABLE DIFFERENCE")
    assert AGG.PREMISE_TEXT == "supported under matched poses" and AGG.G_BOUND_TEXT == "a premise that also holds under G does not come from pose error"


def test_bins_are_closed_on_the_left_like_mains_anatomy_tool():
    """MAIN's size_index: np.searchsorted(edges, v, side="right"): exactly 10 is in 10 to 20, exactly 20 in 20 to 80, exactly 80 in 80 and above (SIZE_EDGES (10, 20, 40, 80) with 20-40 and 40-80 merged)."""
    cases = [(0.5, "below 10 mL"), (9.999999, "below 10 mL"), (10.0, "10 to 20 mL"), (19.999999, "10 to 20 mL"), (20.0, "20 to 80 mL"), (79.999999, "20 to 80 mL"), (80.0, "80 mL and above"),
             (1e4, "80 mL and above")]
    for v, lab in cases:
        assert AGG.bin_label(v) == lab, v
    assert AGG.bin_index(float("nan")) == -1 and AGG.bin_label(float("inf")) is None and AGG.bin_label(None) is None
    edges = np.array((10.0, 20.0, 40.0, 80.0))                                                # the anatomy tool's own function on its own edges, merged
    for v in (0.1, 9.99, 10.0, 15.0, 20.0, 39.99, 40.0, 79.99, 80.0, 500.0):
        idx = int(np.searchsorted(edges, v, side="right"))
        assert AGG.bin_index(v) == {0: 0, 1: 1, 2: 2, 3: 2, 4: 3}[idx]


# ------------------------------------------------------------------------------------------------------------- the words of item 8
def test_word_overestimate_every_word_and_the_boundaries():
    w = AGG.word_overestimate
    assert w(10.0001, 40.0) == "PERSISTS" and w(25.0, 25.0) == "PERSISTS"
    assert w(10.0, 40.0) == "UNCLEAR"                                                          # lo > +10 is strict: lo == +10 is not PERSISTS (and not WITHIN: hi is above +10)
    assert w(-9.999, 9.999) == "WITHIN 10 %" and w(0.0, 0.0) == "WITHIN 10 %" and w(-5.0, 5.0) == "WITHIN 10 %"
    assert w(-10.0, 5.0) == "UNCLEAR"                                                          # lo > -10 is strict
    assert w(-5.0, 10.0) == "UNCLEAR"                                                          # hi < +10 is strict
    assert w(-30.0, -10.0001) == "REVERSED" and w(-50.0, -20.0) == "REVERSED"
    assert w(-30.0, -10.0) == "UNCLEAR"                                                        # hi < -10 is strict
    assert w(-30.0, 30.0) == "UNCLEAR" and w(-12.0, 3.0) == "UNCLEAR" and w(4.0, 13.0) == "UNCLEAR"
    assert w(float("nan"), 3.0) == "NO DATA" and w(3.0, float("nan")) == "NO DATA" and w(None, 1.0) == "NO DATA"


def test_word_overestimate_is_a_partition_that_agrees_with_the_rules_written_out(rng=np.random.default_rng(3)):
    """Random intervals: every interval gets exactly one word and it is the word the four rules of A6 item 8 give, evaluated independently here."""
    for _ in range(4000):
        a, b = sorted(rng.uniform(-40, 40, 2))
        persist, within, reverse = a > 10.0, (a > -10.0 and b < 10.0), b < -10.0
        assert persist + within + reverse <= 1                                                   # the three named words never overlap
        expect = "PERSISTS" if persist else "WITHIN 10 %" if within else "REVERSED" if reverse else "UNCLEAR"
        assert AGG.word_overestimate(a, b) == expect


def test_word_difference_every_word_and_the_boundaries():
    w = AGG.word_difference
    assert w(-9.0, -0.0001) == "PLANE BETTER" and w(-3.0, -3.0) == "PLANE BETTER"
    assert w(-9.0, 0.0) == "NO RESOLVABLE DIFFERENCE"                                         # "lies below 0": hi < 0 is strict
    assert w(0.0001, 9.0) == "CARVE BETTER" and w(2.0, 2.0) == "CARVE BETTER"
    assert w(0.0, 9.0) == "NO RESOLVABLE DIFFERENCE"                                          # "lies above 0": lo > 0 is strict
    assert w(-1.0, 1.0) == "NO RESOLVABLE DIFFERENCE" and w(0.0, 0.0) == "NO RESOLVABLE DIFFERENCE"
    assert w(float("nan"), 1.0) == "NO DATA" and w(-1.0, float("nan")) == "NO DATA"


def test_the_premise_is_supported_only_when_d_is_plane_better():
    assert AGG.premise_supported("PLANE BETTER")
    for word in ("CARVE BETTER", "NO RESOLVABLE DIFFERENCE", "NO DATA", ""):
        assert not AGG.premise_supported(word)


# ------------------------------------------------------------------------------------------------------------- synthetic job outputs
def _row(scene, iid, name, gt, stock, carved, plane, n_gt=1, scored=True):
    return {"scene": scene, "split": "ext", "recipe": "v1", "item_id": iid, "name": name, "rm_kind": "single", "category": "", "family": "", "mesh": "", "mesh_split": "", "shape_kind": "", "dish": "plate",
            "true_vol_ml": gt, "geom_vol_ml": stock, "y": 0.0, "y_unclipped": 0.0, "n_gt": n_gt, "gt_ids": [iid], "gt_names": [name], "touch": 0.0, "asset": "", "container": "plate", "scored": scored,
            "n_kept": 2, "gate": True, "f": {}, "x": {}, "v_final": stock, "v_plane": plane, "v_env": plane, "v_carved": carved}


def write_scan(root, set_, cap, cond, scene, items, gate_used=True, sigma=8.0, refine="refine", views=24, error=None, side=True, frames=24, carved_is_stock=True):
    """One output json of the size runner (= eval.corrfit_dual_run's) and its sidecar: items = [(id, name, gt, stock, carve, plane)]; gate on = the stock volume is the carve one (no second run; `carved_is_stock`
    False keeps the item's own carve volume in `v_carved`, as the real rows may), gate off = plane closing is the stock path and a second run (volume = carve) gives the carve volume."""
    d = Path(root) / set_ / f"{cap}__{cond}"
    (d / "side").mkdir(parents=True, exist_ok=True)
    tag = f"{cap}__{cond}"
    if error:
        (d / f"{scene}.json").write_text(json.dumps({"scene": scene, "tag": tag, "error": error, "scene_row": {"scene": scene}}))
        return
    stock = [_row(scene, i, n, gt, s, ((s if carved_is_stock else c) if gate_used else None), p) for i, n, gt, s, c, p in items]
    carve = None if gate_used else [_row(scene, i, n, gt, c, c, p) for i, n, gt, s, c, p in items]
    why = f"{views} views, azimuth gap 40 deg, sigma {sigma:.1f} mm" if gate_used else f"depth noise estimate {sigma / 1000:.4f} outside (0.0003, 0.012)"
    res = {"scene": scene, "tag": tag, "gate": {"used": gate_used, "why": why, "sigma_mm": sigma, "margin_mm": sigma, "has_carve_info": True, "forced_rung": False},
           "scene_row": {"scene": scene, "split": "ext", "recipe": "v1", "dish": "plate", "frames": frames}, "rows_stock": stock, "rows_carve": carve}
    (d / f"{scene}.json").write_text(json.dumps(res))
    if side:
        (d / "side" / f"{scene}.json").write_text(json.dumps({"schema": 1, "scene": scene, "refine_mode": refine, "refine_accepted": refine == "refine", "gate_on": gate_used, "sigma_mm": sigma, "views": views,
                                                              "views_source": "gate_why", "seconds": 100.0}))


SIZES = (3.0, 6.0, 9.0, 12.0, 18.0, 30.0, 60.0, 100.0, 150.0)


def synth_set(root, set_="S285", scenes=12, caps=("T0", "T2"), conds=("RF", "G"), carve_factor=None, plane_factor=None, gate_used=True, sigma=8.0, refine="refine"):
    """scenes x caps x conds, 9 items per scene (true volumes SIZES); carve = carve_factor(size, cap, cond) x true, plane = plane_factor(...) x true, the stock volume is the carve one when the gate is on."""
    carve_factor = carve_factor or (lambda v, cap, cond: 1.0 + 0.3 * (v < 10.0))
    plane_factor = plane_factor or (lambda v, cap, cond: 1.02)
    names = [f"s99{k:04d}" for k in range(scenes)]
    for cap in caps:
        for cond in conds:
            for k, sc in enumerate(names):
                jit = 1.0 + 0.01 * ((k % 5) - 2)
                items = []
                for j, v in enumerate(SIZES):
                    c, p = v * carve_factor(v, cap, cond) * jit, v * plane_factor(v, cap, cond) * jit
                    items.append((j + 1, f"food{j}", v, c if gate_used else p, c, p))
                write_scan(root, set_, cap, cond, sc, items, gate_used=gate_used, sigma=sigma, refine=refine)
    return names


# ------------------------------------------------------------------------------------------------------------- the statistics against plain numpy
def test_bin_statistics_equal_a_plain_numpy_recomputation(tmp_path):
    names = synth_set(tmp_path, scenes=10, caps=("T2",), conds=("RF",), carve_factor=lambda v, c, d: 1.3 if v < 10 else 1.05, plane_factor=lambda v, c, d: 0.95 if v < 10 else 1.0)
    rows, scans, info = AGG.load_cell(tmp_path, "S285", "T2", "RF")
    assert len(rows) == 90 and len(scans) == 10 and info["errors"] == {} and info["missing"] == []
    ct = AGG.cell_tables(rows, scans, BOOT)
    small = [r for r in rows if r["gt"] < 10.0]
    assert ct["bins"]["below 10 mL"]["n"] == len(small) == 30 and ct["bins"]["below 10 mL"]["n_scenes"] == 10
    sg = np.array([100 * (r["carve"] - r["gt"]) / r["gt"] for r in small])
    ap = np.array([abs(x) for x in sg])
    st = ct["bins"]["below 10 mL"]["carve"]
    assert st["signed"][0] == pytest.approx(np.median(sg)) and st["ape"][0] == pytest.approx(np.median(ap))
    assert np.median(sg) == pytest.approx(30.0, abs=1.5)
    pl = np.array([100 * abs(r["plane"] - r["gt"]) / r["gt"] for r in small])
    pc = ct["bins"]["below 10 mL"]["plane_minus_carve"]
    assert pc["item_median_delta"][0] == pytest.approx(np.median(pl - ap)) and pc["delta_ape"][0] == pytest.approx(np.median(pl) - np.median(ap))     # D = median of the per-item differences
    assert pc["item_median_delta"][2] < 0 and AGG.word_difference(pc["item_median_delta"][1], pc["item_median_delta"][2]) == "PLANE BETTER"
    assert ct["bins"]["below 10 mL"]["share_carve"]["share"][0] == 1.0                      # gate on everywhere: every item goes to carve
    big = ct["bins"]["80 mL and above"]
    assert big["n"] == 20 and big["carve"]["signed"][0] == pytest.approx(5.0, abs=0.7)
    assert sum(ct["bins"][lab]["n"] for lab in AGG.SIZE_LABELS) == ct["all"]["n"] == 90      # the four bins partition the items


def test_exactly_ten_ml_is_in_the_second_bin_in_the_tables(tmp_path):
    write_scan(tmp_path, "S285", "T2", "RF", "s990000", [(1, "a", 10.0, 11.0, 11.0, 10.5), (2, "b", 9.999, 11.0, 11.0, 10.5), (3, "c", 80.0, 81.0, 81.0, 80.5), (4, "d", 20.0, 21.0, 21.0, 20.5)])
    rows, scans, _ = AGG.load_cell(tmp_path, "S285", "T2", "RF")
    ct = AGG.cell_tables(rows, scans, 50)
    assert [ct["bins"][lab]["n"] for lab in AGG.SIZE_LABELS] == [1, 1, 1, 1]


def test_items_that_cannot_enter_a_table_are_counted_not_dropped_silently(tmp_path):
    write_scan(tmp_path, "S285", "T2", "RF", "s990000", [(1, "a", 20.0, 22.0, 22.0, 21.0), (2, "b", 30.0, 33.0, float("nan"), 31.0)])
    d = tmp_path / "S285" / "T2__RF"
    j = json.loads((d / "s990000.json").read_text())
    j["rows_stock"][1]["v_carved"] = None                                                         # carving impossible for item 2 (the collector gives NaN)
    j["rows_stock"].append(_row("s990000", 3, "c", 40.0, 41.0, 41.0, 40.0, n_gt=2))               # two GT owners: not a published row
    j["rows_stock"].append(_row("s990000", 4, "d", 0.5, 0.6, 0.6, 0.5, scored=False))             # below 1 mL: not scored
    (d / "s990000.json").write_text(json.dumps(j))
    rows, scans, _ = AGG.load_cell(tmp_path, "S285", "T2", "RF")
    X, info = AGG.policy_X(rows)
    assert len(X["stock"][AGG.RUNG]) == 1 and info["not_eligible"] == 2 and info["nan_volume"] == 1 and info["n_rows"] == 4


def test_slope_of_log_error_on_log_volume_is_recovered(tmp_path):
    # carve error in mL = 0.8 sqrt(v): the signature of a fixed surface layer; the slope is 0.5 exactly
    synth_set(tmp_path, scenes=8, caps=("T2",), conds=("RF",), carve_factor=lambda v, c, d: 1.0 + 0.8 * math.sqrt(v) / v, plane_factor=lambda v, c, d: 1.0)
    rows, scans, _ = AGG.load_cell(tmp_path, "S285", "T2", "RF")
    sl = AGG.cell_tables(rows, scans, BOOT)["slope"]
    assert sl["slope"][0] == pytest.approx(0.5, abs=0.02) and sl["slope"][1] <= 0.5 + 0.02 and sl["slope"][2] >= 0.5 - 0.02 and sl["n_zero_error"] == 0


def test_scan_statistics_sigma_and_the_refusal_share(tmp_path):
    for k, (sg, ref) in enumerate([(5.0, "refine"), (7.0, "refine"), (13.0, "refused"), (15.0, "none"), (9.0, "refine")]):
        write_scan(tmp_path, "V95", "T0", "RF", f"s99{k:04d}", [(1, "a", 30.0, 33.0, 33.0, 31.0)], sigma=sg, refine=ref, gate_used=sg <= 12.0)
    rows, scans, _ = AGG.load_cell(tmp_path, "V95", "T0", "RF")
    sc = AGG.scan_stats(scans, BOOT)
    assert sc["n"] == 5 and sc["sigma_mm"][0] == 9.0                                                # median of 5, 7, 9, 13, 15
    assert sc["refusal_share"][0] == pytest.approx(2 / 5)                                           # any mode other than `refine` is a refusal (A3 item 5): refused and none
    assert sc["gate_on_share"][0] == pytest.approx(3 / 5)


def test_rf_minus_c0_and_g_minus_c0_are_paired_per_item_by_bin(tmp_path):
    names = synth_set(tmp_path, scenes=6, caps=("T2",), conds=("RF", "G", "C0"), carve_factor=lambda v, c, d: {"RF": 1.20, "G": 1.10, "C0": 1.35}[d], plane_factor=lambda v, c, d: 1.0)
    by = {c: AGG.load_cell(tmp_path, "S285", "T2", c)[0] for c in ("RF", "G", "C0")}
    out = AGG.vs_c0(by, boot=BOOT)
    jit = np.array([1.0 + 0.01 * ((k % 5) - 2) for k in range(6)])                               # the synthetic scene jitter multiplies every volume of a scene
    rf = np.repeat(100 * (1.20 - 1.35) * jit, 3)                                                  # 3 items below 10 mL per scene
    assert out["RF"]["below 10 mL"]["item_median"][0] == pytest.approx(np.median(rf)) and out["G"]["below 10 mL"]["item_median"][0] == pytest.approx(np.median(np.repeat(100 * (1.10 - 1.35) * jit, 3)))
    assert out["RF"]["below 10 mL"]["item_median"][0] == pytest.approx(-15.0, abs=0.3) and out["G"]["below 10 mL"]["item_median"][0] == pytest.approx(-25.0, abs=0.3)
    assert out["RF"]["all"]["n"] == 54 and out["RF"]["below 10 mL"]["n"] == 18
    # only the items both conditions hold are paired: drop C0 of two scenes
    for sc in names[:2]:
        (tmp_path / "S285" / "T2__C0" / f"{sc}.json").unlink()
    by["C0"] = AGG.load_cell(tmp_path, "S285", "T2", "C0")[0]
    assert AGG.vs_c0(by, boot=BOOT)["RF"]["all"]["n"] == 36


# ------------------------------------------------------------------------------------------------------------- words end to end
def _words_world(tmp_path, t2_rf_carve=1.3, t2_rf_plane=1.02, t2_g_carve=1.3, t2_g_plane=1.02, t0_rf_carve=1.0, t0_rf_plane=1.0, t0_g_carve=1.0, t0_g_plane=1.0):
    table = {("T2", "RF"): (t2_rf_carve, t2_rf_plane), ("T2", "G"): (t2_g_carve, t2_g_plane), ("T0", "RF"): (t0_rf_carve, t0_rf_plane), ("T0", "G"): (t0_g_carve, t0_g_plane)}
    synth_set(tmp_path, scenes=14, carve_factor=lambda v, cap, cond: table[cap, cond][0] if v < 20 else 1.02, plane_factor=lambda v, cap, cond: table[cap, cond][1] if v < 20 else 1.0)
    res, _ = AGG.build_tables(tmp_path, ["S285"], BOOT)
    return res


def test_words_persist_and_plane_better_support_the_premise_and_the_bound_sentence(tmp_path):
    res = _words_world(tmp_path)
    t2 = res["words"]["caps"]["T2"]
    for lab in AGG.SMALL_BINS:
        assert t2["RF"][lab]["overestimate"] == "PERSISTS" and t2["RF"][lab]["difference"] == "PLANE BETTER"
        assert t2["G"][lab]["overestimate"] == "PERSISTS" and t2["G"][lab]["difference"] == "PLANE BETTER"
    assert t2["premise_text"] == "supported under matched poses" and t2["g_bound"] == AGG.G_BOUND_TEXT
    t0 = res["words"]["caps"]["T0"]                                                                 # T0 carves exactly: no over-estimate, no difference
    assert t0["RF"]["below 10 mL"]["overestimate"] == "WITHIN 10 %" and t0["RF"]["below 10 mL"]["difference"] == "NO RESOLVABLE DIFFERENCE"
    assert t0["premise_text"] == "not supported under matched poses" and t0["g_bound"] is None
    md = AGG.render_md(res)
    assert "**PERSISTS**" in md and "**PLANE BETTER**" in md and "supported under matched poses" in md and AGG.G_BOUND_TEXT in md
    w0 = md.index("Words of A6 item 8")
    assert md.index("### S285 T2", w0) < md.index("### S285 T0", w0)                                  # T2 is read first


def test_premise_not_supported_when_carve_is_better_or_reversed(tmp_path):
    res = _words_world(tmp_path, t2_rf_carve=1.02, t2_rf_plane=0.7, t2_g_carve=0.7, t2_g_plane=1.02)
    t2 = res["words"]["caps"]["T2"]
    assert t2["RF"]["below 10 mL"]["difference"] == "CARVE BETTER" and not t2["RF"]["premise_supported"] and t2["premise_text"].startswith("not ")
    assert t2["G"]["below 10 mL"]["overestimate"] == "REVERSED" and t2["g_bound"] is None


def test_premise_under_rf_only_prints_no_bound_sentence(tmp_path):
    res = _words_world(tmp_path, t2_rf_carve=1.3, t2_rf_plane=1.0, t2_g_carve=1.02, t2_g_plane=1.02)
    t2 = res["words"]["caps"]["T2"]
    assert t2["RF"]["premise_supported"] and not t2["G"]["premise_supported"] and t2["g_bound"] is None


def test_words_only_for_s285(tmp_path):
    synth_set(tmp_path, set_="V95", scenes=5, caps=("T2",), conds=("RF",))
    res, _ = AGG.build_tables(tmp_path, ["V95"], BOOT)
    assert "words" not in res and "S285" not in res["sets"]


# ------------------------------------------------------------------------------------------------------------- the item table (A6 item 10)
def test_item_table_has_the_declared_columns_and_one_row_per_item(tmp_path):
    synth_set(tmp_path, scenes=3, caps=("T2",), conds=("RF",), gate_used=False, sigma=14.0, refine="refused")
    rows, scans, _ = AGG.load_cell(tmp_path, "S285", "T2", "RF")
    tab = AGG.item_rows_table(rows)
    assert AGG.ITEM_COLS[:13] == ("set", "capture", "condition", "scene", "item_id", "true_vol_ml", "v_stock_ml", "v_carve_ml", "v_plane_ml", "gate_path", "sigma_mm", "refinement", "views")
    assert len(tab) == 27 and all(set(AGG.ITEM_COLS) <= set(r) for r in tab)
    r0 = tab[0]
    assert (r0["set"], r0["capture"], r0["condition"], r0["gate_path"], r0["refinement"], r0["sigma_mm"], r0["eligible"]) == ("S285", "T2", "RF", "plane", "refused", 14.0, 1)
    out = tmp_path / "tab.csv"
    AGG.write_csv(out, tab, AGG.ITEM_COLS)
    back = list(csv.DictReader(open(out)))
    assert len(back) == 27 and list(back[0]) == list(AGG.ITEM_COLS) and back[0]["v_stock_ml"] == repr(tab[0]["v_stock_ml"])


# ------------------------------------------------------------------------------------------------------------- gate G6 on the committed tier-1 rows, with negative controls
@pytest.fixture(scope="module")
def ref():
    return AGG.load_ref()


def d21_world(root, ref, perturb=None, drop=(), only_caps=("T0", "T2")):
    """Dual outputs of D21 whose stock column IS the tier-1 row (tag <cap>__<cond>) and whose forced-carve column IS the twin row (tag <cap>__<cond>c).  perturb[(cap, cond, scene, column)] = multiplier."""
    perturb = perturb or {}
    for cap in only_caps:
        for cond in AGG.G6_CONDS:
            st, tw = ref[f"{cap}__{cond}"], ref[f"{cap}__{cond}c"]
            by: dict = {}
            for (sc, i), r in st.items():
                by.setdefault(sc, []).append((i, r))
            for sc, lst in by.items():
                if (cap, cond, sc) in drop:
                    continue
                gate_used = all(r["path"] == "carve" for _, r in lst)
                items = []
                for i, r in sorted(lst, key=lambda x: x[0]):
                    gt = r["gt_ml"]
                    stock = (gt + r["total_ml"]) * perturb.get((cap, cond, sc, "stock"), 1.0)
                    carve = (gt + tw[(sc, i)]["total_ml"]) * perturb.get((cap, cond, sc, "carve"), 1.0)
                    items.append((i, r["name"], gt, stock, carve, stock))
                if gate_used and any(abs((gt + tw[(sc, i)]["total_ml"]) - (gt + st[(sc, i)]["total_ml"])) > 1e-9 for (i, _r) in lst for gt in [st[(sc, i)]["gt_ml"]]):
                    raise AssertionError("the committed twin of a gate-on scene differs from its untwinned row: the reference is not what G4 says")
                write_scan(root, "D21", cap, cond, sc, items, gate_used=gate_used, carved_is_stock=False)


def test_g6_passes_when_both_columns_equal_the_committed_rows(tmp_path, ref):
    d21_world(tmp_path, ref)
    scenes = sorted({k[0] for k in ref["T0__G"]})
    assert len(scenes) == 21
    g = AGG.grade_g6(tmp_path, scenes, ref, strict=True)
    assert g["status"] == "PASS" and not g["stop"] and not g["env_drift"] and g["max_abs_diff_ml"] < 1e-9
    assert set(g["cells"]) == {"T0__G", "T0__RF", "T2__G", "T2__RF"}
    for cell in g["cells"].values():
        for col in ("stock", "carve"):
            assert cell[col]["status"] == "PASS" and cell[col]["n_items"] == 66 and cell[col]["item_set_equal"] and cell[col]["path_equal"] and cell[col]["name_mismatches"] == 0
        assert cell["scenes_missing"] == []
    json.dumps(g, default=float)


def test_g6_env_drift_within_a_tenth_of_a_percent_and_stop_beyond(tmp_path, ref):
    d21_world(tmp_path, ref, perturb={("T0", "G", "s901000", "stock"): 1.0005})
    scenes = sorted({k[0] for k in ref["T0__G"]})
    g = AGG.grade_g6(tmp_path, scenes, ref, strict=True)
    assert g["status"] == "PASS_ENV_DRIFT" and g["env_drift"] and not g["stop"] and g["cells"]["T0__G"]["stock"]["status"] == "PASS_ENV_DRIFT"
    d21_world(tmp_path / "b", ref, perturb={("T0", "G", "s901000", "stock"): 1.01})
    g2 = AGG.grade_g6(tmp_path / "b", scenes, ref, strict=True)
    assert g2["status"] == "STOP" and g2["stop"] and g2["cells"]["T0__G"]["stock"]["status"] == "STOP"


@pytest.mark.parametrize("what", ["stock", "carve"])
def test_g6_a_deliberately_wrong_row_gives_stop_in_either_column(tmp_path, ref, what):
    """Every D21 scan has the gate on under G and RF in the committed rows (66 of 66 items on the carve path in all eight tags), so the two columns are separate numbers of the job output here."""
    d21_world(tmp_path, ref, perturb={("T2", "RF", "s902004", what): 1.2})
    g = AGG.grade_g6(tmp_path, sorted({k[0] for k in ref["T0__G"]}), ref, strict=True)
    assert g["status"] == "STOP" and g["stop"]
    other = "carve" if what == "stock" else "stock"
    assert g["cells"]["T2__RF"][what]["status"] == "STOP" and g["cells"]["T2__RF"][other]["status"] == "PASS"
    assert g["cells"]["T2__RF"][what]["worst_item"][0] == "s902004"
    assert all(g["cells"][c][col]["status"] == "PASS" for c in g["cells"] if c != "T2__RF" for col in ("stock", "carve"))


def test_g6_wrong_gate_path_gives_stop_even_when_the_volumes_agree(tmp_path, ref):
    d21_world(tmp_path, ref)
    scenes = sorted({k[0] for k in ref["T0__G"]})
    d = tmp_path / "D21" / "T0__G"
    j = json.loads((d / "s902004.json").read_text())
    j["gate"]["used"] = not j["gate"]["used"]                                                      # the other path, same numbers (rows_carve present or not does not matter for the stock column)
    (d / "s902004.json").write_text(json.dumps(j))
    g = AGG.grade_g6(tmp_path, scenes, ref, strict=True)
    assert g["status"] == "STOP" and g["cells"]["T0__G"]["stock"]["path_equal"] is False and g["cells"]["T0__G"]["stock"]["path_changed"]


def test_g6_missing_and_extra_items_and_unlisted_scene_are_a_stop(tmp_path, ref):
    d21_world(tmp_path, ref)
    scenes = sorted({k[0] for k in ref["T0__G"]})
    d = tmp_path / "D21" / "T2__G"
    j = json.loads((d / "s902000.json").read_text())
    j["rows_stock"] = j["rows_stock"][:-1]                                                         # one item of the published set is absent from the job output
    (d / "s902000.json").write_text(json.dumps(j))
    g = AGG.grade_g6(tmp_path, scenes, ref, strict=True)
    assert g["status"] == "STOP" and g["cells"]["T2__G"]["stock"]["item_set_equal"] is False and g["cells"]["T2__G"]["stock"]["missing_in_new"]
    d21_world(tmp_path / "x", ref)
    jx = json.loads((tmp_path / "x" / "D21" / "T0__RF" / "s902000.json").read_text())
    jx["rows_stock"].append(_row("s902000", 99, "ghost", 10.0, 11.0, 11.0, 10.0))                  # an item the published rows do not have
    (tmp_path / "x" / "D21" / "T0__RF" / "s902000.json").write_text(json.dumps(jx))
    assert AGG.grade_g6(tmp_path / "x", scenes, ref, strict=True)["status"] == "STOP"


def test_g6_strict_requires_every_requested_scan_and_an_errored_scan_counts_as_missing(tmp_path, ref):
    d21_world(tmp_path, ref, drop={("T2", "G", "s901006")})
    scenes = sorted({k[0] for k in ref["T0__G"]})
    g = AGG.grade_g6(tmp_path, scenes, ref, strict=True)
    assert g["status"] == "STOP" and g["missing"] and g["cells"]["T2__G"]["scenes_missing"] == ["s901006"]
    loose = AGG.grade_g6(tmp_path, scenes, ref, strict=False)
    assert loose["status"] == "PASS" and loose["missing"]                                          # without strict only the scenes present are graded (the record still says what is missing)
    write_scan(tmp_path, "D21", "T2", "G", "s901006", [], error="RuntimeError('boom')")
    g2 = AGG.grade_g6(tmp_path, scenes, ref, strict=True)
    assert g2["status"] == "STOP" and g2["cells"]["T2__G"]["errors"]["s901006"].startswith("RuntimeError")


def test_g6_on_one_capture_only(tmp_path, ref):
    d21_world(tmp_path, ref, only_caps=("T0",))
    scenes = sorted({k[0] for k in ref["T0__G"]})
    g = AGG.grade_g6(tmp_path, scenes, ref, caps=("T0",), strict=True)
    assert g["status"] == "PASS" and set(g["cells"]) == {"T0__G", "T0__RF"}
    assert AGG.grade_g6(tmp_path, scenes, ref, caps=("T0", "T2"), strict=True)["status"] == "STOP"


def test_g6_cli_exit_codes(tmp_path, ref):
    d21_world(tmp_path / "ok", ref)
    scenes = tmp_path / "scenes.txt"
    scenes.write_text("".join(f"{s}\n" for s in sorted({k[0] for k in ref["T0__G"]})))
    out = tmp_path / "g6.json"
    assert AGG.main(["g6", "--root", str(tmp_path / "ok"), "--scenes", str(scenes), "--strict", "--out", str(out)]) == 0
    assert json.loads(out.read_text())["status"] == "PASS"
    d21_world(tmp_path / "stop", ref, perturb={("T0", "RF", "s901000", "stock"): 1.5})
    assert AGG.main(["g6", "--root", str(tmp_path / "stop"), "--scenes", str(scenes), "--strict"]) == 3                      # a STOP is exit 3: the code the Slurm task hands on
    d21_world(tmp_path / "gone", ref, drop={("T0", "G", "s901000")})
    assert AGG.main(["g6", "--root", str(tmp_path / "gone"), "--scenes", str(scenes), "--strict"]) == 4                      # strict: a scan without a result is exit 4 (the sbatch makes it exit 6)
    assert AGG.main(["g6", "--root", str(tmp_path / "gone"), "--scenes", "s901000,s902000", "--caps", "T0", "--strict"]) == 4


# ------------------------------------------------------------------------------------------------------------- the committed reference
def test_the_committed_g6_reference_is_exactly_the_eight_tags_of_items_csv():
    assert AGG.G6_TAGS == ("T0__G", "T0__Gc", "T0__RF", "T0__RFc", "T2__G", "T2__Gc", "T2__RF", "T2__RFc")
    ref_rows = list(csv.DictReader(open(AGG.G6_REF)))
    assert len(ref_rows) == 8 * 66 and {r["tag"] for r in ref_rows} == set(AGG.G6_TAGS) and {r["rung"] for r in ref_rows} == {"B"}
    if not ITEMS_CSV.exists():
        pytest.skip("results/par_posereal/items.csv is not in this checkout")
    src = [r for r in csv.DictReader(open(ITEMS_CSV)) if r["tag"] in AGG.G6_TAGS and r["rung"] == "B"]
    assert src == ref_rows                                                                          # byte for byte the same values, same order


def test_make_g6_ref_reproduces_the_committed_file(tmp_path):
    if not ITEMS_CSV.exists():
        pytest.skip("results/par_posereal/items.csv is not in this checkout")
    out = tmp_path / "ref.csv"
    assert AGG.make_g6_ref(ITEMS_CSV, out) == 528
    assert out.read_bytes() == AGG.G6_REF.read_bytes()


# ------------------------------------------------------------------------------------------------------------- gate G7 against a synthetic copy of the sealed rows
SEALED_COLS = ["arm", "scene", "gid", "true_name", "V_g", "convexity", "convex", "family", "family_fresh", "mesh_in_old_pool", "recipe", "variant", "found", "row_item", "V_hat", "ape", "signed", "pred_name", "exact"]


def sealed_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SEALED_COLS)
        w.writeheader()
        for r in rows:
            w.writerow({**{c: "" for c in SEALED_COLS}, **r})


def test_g7_compares_the_stock_column_of_c0_with_the_sealed_gtm_arms(tmp_path):
    items = {s: [(1, "a", 8.0, 9.5, 9.5, 8.4), (2, "b", 40.0, 41.0, 41.0, 39.0)] for s in ("s990000", "s990002", "s990005")}
    pub = []
    for cap, arm in (("T0", "GTM_T0"), ("T2", "GTM_T2")):
        for s, its in items.items():
            for i, n, gt, stock, c, p in its:
                write_scan(tmp_path, "S285", cap, "C0", s, [(i2, n2, g2, s2 * (1.0 if cap == "T0" else 1.0), c2, p2) for i2, n2, g2, s2, c2, p2 in its])
                pub.append({"arm": arm, "scene": s, "gid": i, "V_g": gt, "found": 1, "V_hat": stock})
    for r in [{"arm": "BASE", "scene": "s990000", "gid": 1, "V_g": 8.0, "found": 1, "V_hat": 123.0}, {"arm": "GTM_T0", "scene": "s990002", "gid": 7, "V_g": 5.0, "found": 0, "V_hat": 0.0}]:
        pub.append(r)                                                                               # another arm is ignored; a missed item (found 0) is not a published row
    rows = tmp_path / "rows_items.csv"
    sealed_csv(rows, pub)
    g = AGG.grade_g7(tmp_path, rows)
    assert g["status"] == "PASS" and g["blocks"] is False and g["arms"] == {"T0": "GTM_T0", "T2": "GTM_T2"}
    assert all(v["n_items"] == 6 and v["item_set_equal"] for v in g["per_cap"].values()) and g["sealed_rows_sha256"] and "sizepolicy" in g
    # negative controls: a deliberately wrong stock volume and a missing item
    write_scan(tmp_path, "S285", "T2", "C0", "s990005", [(1, "a", 8.0, 10.5, 10.5, 8.4), (2, "b", 40.0, 41.0, 41.0, 39.0)])
    assert AGG.grade_g7(tmp_path, rows)["status"] == "STOP"
    write_scan(tmp_path, "S285", "T2", "C0", "s990005", [(1, "a", 8.0, 9.5, 9.5, 8.4)])
    gm = AGG.grade_g7(tmp_path, rows)
    assert gm["status"] == "STOP" and gm["per_cap"]["T2"]["item_set_equal"] is False
    write_scan(tmp_path, "S285", "T2", "C0", "s990005", [(1, "a", 8.0, 9.5 + 5e-6, 9.5, 8.4), (2, "b", 40.0, 41.0, 41.0, 39.0)])
    assert AGG.grade_g7(tmp_path, rows)["status"] == "PASS_ENV_DRIFT"                              # 5e-6 mL is above 1e-6 and far below 0.1 % of the volume


def test_g7_without_a_c0_result_is_not_available_and_blocks_nothing(tmp_path):
    rows = tmp_path / "rows_items.csv"
    sealed_csv(rows, [{"arm": "GTM_T0", "scene": "s990000", "gid": 1, "V_g": 8.0, "found": 1, "V_hat": 9.0}])
    g = AGG.grade_g7(tmp_path, rows)
    assert g["status"] == "NA" and g["blocks"] is False


# ------------------------------------------------------------------------------------------------------------- the command line
def test_agg_cli_writes_items_tables_words_and_gates_and_returns_3_on_a_g6_stop(tmp_path):
    root = tmp_path / "out"
    synth_set(root, scenes=8)
    synth_set(root, set_="S285", scenes=8, caps=("T0", "T2"), conds=("C0",), carve_factor=lambda v, c, d: 1.35)
    ref_ = AGG.load_ref()
    d21_world(root, ref_)
    scenes = tmp_path / "d21.txt"
    scenes.write_text("".join(f"{s}\n" for s in sorted({k[0] for k in ref_["T0__G"]})))
    outd = tmp_path / "res"
    rc = AGG.main(["agg", "--root", str(root), "--out", str(outd), "--sets", "S285,D21", "--boot", "100", "--d21-scenes", str(scenes)])
    assert rc == 0
    for f in ("items_S285.csv", "items_D21.csv", "scans_S285.csv", "tables.json", "tables.md", "gates.json"):
        assert (outd / f).is_file(), f
    md = (outd / "tables.md").read_text()
    assert "Words of A6 item 8" in md and "G6 (D21, graded as G2): **PASS**" in md and "RF minus C0" in md
    tab = json.loads((outd / "tables.json").read_text())
    assert tab["boot"] == 100 and tab["sets"]["S285"]["cells"]["T2__RF"]["all"]["n"] == 72 and "words" in tab and tab["gates"]["G6"]["status"] == "PASS"
    d21_world(root, ref_, perturb={("T2", "RF", "s902000", "stock"): 1.4})
    assert AGG.main(["agg", "--root", str(root), "--out", str(outd), "--sets", "D21", "--boot", "50", "--d21-scenes", str(scenes)]) == 3


# ------------------------------------------------------------------------------------------------------------- the two readings of D (reviewer finding: A6 says "paired per-item difference" and "paired difference")
def _pattern_world(root, scenes=20):
    """7 items of 5 mL per scene, the same pattern in every scene.  Carve APE c = [20, 40, 60, 80, 100, 100, 100] %, plane APE p = c + 1 for the first four items and 1 % for the last three: the per-item
    differences p - c are [+1, +1, +1, +1, -99, -99, -99] (median +1: carve is better for most items) while the medians are 80 for carve and 21 for plane (difference of medians -59: plane better)."""
    c = [20.0, 40.0, 60.0, 80.0, 100.0, 100.0, 100.0]
    p = [21.0, 41.0, 61.0, 81.0, 1.0, 1.0, 1.0]
    for k in range(scenes):
        items = [(j + 1, f"f{j}", 5.0, 5.0 * (1 + c[j] / 100), 5.0 * (1 + c[j] / 100), 5.0 * (1 + p[j] / 100)) for j in range(7)]
        write_scan(root, "S285", "T2", "RF", f"s99{k:04d}", items, gate_used=True)


def test_d_is_the_median_of_the_per_item_differences_and_the_other_reading_is_printed_with_its_own_word(tmp_path):
    _pattern_world(tmp_path)
    rows, scans, _ = AGG.load_cell(tmp_path, "S285", "T2", "RF")
    ct = AGG.cell_tables(rows, scans, BOOT)
    pc = ct["bins"]["below 10 mL"]["plane_minus_carve"]
    assert pc["item_median_delta"][0] == pytest.approx(1.0) and pc["delta_ape"][0] == pytest.approx(21.0 - 80.0)
    w = AGG.words_for({("T2", "RF"): ct})["caps"]["T2"]["RF"]["below 10 mL"]
    assert w["difference"] == "CARVE BETTER" and w["difference_of_medians_word"] == "PLANE BETTER" and w["readings_agree"] is False        # the declared word is the per-item one
    assert AGG.words_for({("T2", "RF"): ct})["caps"]["T2"]["RF"]["premise_supported"] is False                                          # the premise follows the declared reading
    res = {"boot": BOOT, "sets": {"S285": {"cells": {"T2__RF": ct}, "inputs": {}}}, "vs_c0": {}, "words": AGG.words_for({("T2", "RF"): ct}), "gates": {}}
    md = AGG.render_md(res)
    assert "DIFFERS from the declared reading" in md and "difference of the two medians" in md and "**CARVE BETTER**" in md


def test_the_two_readings_agree_when_the_effect_is_uniform(tmp_path):
    synth_set(tmp_path, scenes=10, caps=("T2",), conds=("RF",), carve_factor=lambda v, c, d: 1.3 if v < 10 else 1.02, plane_factor=lambda v, c, d: 1.02)
    rows, scans, _ = AGG.load_cell(tmp_path, "S285", "T2", "RF")
    ct = AGG.cell_tables(rows, scans, BOOT)
    w = AGG.words_for({("T2", "RF"): ct})["caps"]["T2"]["RF"]["below 10 mL"]
    assert w["readings_agree"] and w["difference"] == w["difference_of_medians_word"] == "PLANE BETTER"


def test_premise_text_says_so_when_the_bin_has_no_data(tmp_path):
    synth_set(tmp_path, scenes=6, caps=("T2",), conds=("RF",), carve_factor=lambda v, c, d: 1.0, plane_factor=lambda v, c, d: 1.0)
    for sc in range(6):                                                                              # keep only the items of 20 mL and more
        f = tmp_path / "S285" / "T2__RF" / f"s99{sc:04d}.json"
        j = json.loads(f.read_text())
        j["rows_stock"] = [r for r in j["rows_stock"] if r["true_vol_ml"] >= 20.0]
        f.write_text(json.dumps(j))
    res, _ = AGG.build_tables(tmp_path, ["S285"], BOOT)
    t2 = res["words"]["caps"]["T2"]
    assert t2["RF"]["below 10 mL"]["difference"] == "NO DATA" and t2["premise_text"] == "not supported under matched poses (no data in that bin)" and t2["g_bound"] is None


def test_carve_share_with_gates_on_and_off(tmp_path):
    for k in range(6):
        on = k < 3
        items = [(j + 1, f"f{j}", 30.0, 33.0, 33.0, 31.0) if on else (j + 1, f"f{j}", 30.0, 31.0, 36.0, 31.0) for j in range(4)]
        write_scan(tmp_path, "S285", "T2", "RF", f"s99{k:04d}", items, gate_used=on)
    rows, scans, _ = AGG.load_cell(tmp_path, "S285", "T2", "RF")
    ct = AGG.cell_tables(rows, scans, BOOT)
    assert ct["all"]["share_carve"]["share"][0] == pytest.approx(0.5) and ct["bins"]["20 to 80 mL"]["share_carve"]["n"] == 24
    assert ct["all"]["stock"]["signed"][0] == pytest.approx(np.median([10.0] * 12 + [100 * (31 - 30) / 30] * 12)) and ct["all"]["carve"]["signed"][0] == pytest.approx(np.median([10.0] * 12 + [20.0] * 12))
    assert ct["scans"]["gate_on_share"][0] == pytest.approx(0.5)


def test_item_table_records_where_the_number_of_views_came_from(tmp_path):
    write_scan(tmp_path, "S285", "T2", "RF", "s990000", [(1, "a", 30.0, 33.0, 33.0, 31.0)])
    rows, _, _ = AGG.load_cell(tmp_path, "S285", "T2", "RF")
    assert AGG.item_rows_table(rows)[0]["views_source"] == "gate_why" and AGG.ITEM_COLS[-1] == "views_source"


# ------------------------------------------------------------------------------------------------------------- G6: nothing graded is never a pass; the truth is graded
def test_g6_a_scene_whose_items_are_all_ineligible_is_a_stop_not_na(tmp_path, ref):
    d21_world(tmp_path, ref)
    scenes = sorted({k[0] for k in ref["T0__G"]})
    d = tmp_path / "D21" / "T0__G"
    j = json.loads((d / "s901004.json").read_text())
    for r in j["rows_stock"]:
        r["scored"] = False                                                                           # the collector still reports the rows: nothing is eligible, nothing can be graded
    (d / "s901004.json").write_text(json.dumps(j))
    one = AGG.grade_g6(tmp_path, ["s901004"], ref, strict=True)
    assert one["cells"]["T0__G"]["stock"]["status"] == "STOP" and "no item" in one["cells"]["T0__G"]["stock"]["why"] and one["status"] == "STOP"      # a per-task grade of one scene
    assert AGG.grade_g6(tmp_path, scenes, ref, strict=True)["status"] == "STOP"


def test_g6_the_job_s_true_volume_must_equal_the_reference(tmp_path, ref):
    d21_world(tmp_path, ref)
    scenes = sorted({k[0] for k in ref["T0__G"]})
    d = tmp_path / "D21" / "T2__RF"
    j = json.loads((d / "s902000.json").read_text())
    for r in j["rows_stock"]:
        r["true_vol_ml"] = r["true_vol_ml"] * 1.05                                                     # a different truth (the volumes themselves unchanged)
    (d / "s902000.json").write_text(json.dumps(j))
    g = AGG.grade_g6(tmp_path, scenes, ref, strict=True)
    cell = g["cells"]["T2__RF"]["stock"]
    assert g["status"] == "STOP" and cell["status"] == "STOP" and "true volume" in cell["why"] and cell["max_abs_diff_gt_ml"] > 1e-6


def test_g6_strict_stops_on_a_requested_scene_without_reference_rows(tmp_path, ref):
    d21_world(tmp_path, ref)
    g = AGG.grade_g6(tmp_path, ["s902000", "s999999"], ref, strict=True)
    assert g["status"] == "STOP" and any("no reference rows" in c[col].get("why", "") for c in g["cells"].values() for col in ("stock", "carve"))
    assert AGG.grade_g6(tmp_path, ["s902000"], ref, strict=True)["status"] == "PASS"


def test_g6_a_forced_carve_column_that_is_not_finite_is_a_stop(tmp_path, ref):
    d21_world(tmp_path, ref, perturb={("T0", "G", "s901002", "carve"): float("nan")})
    g = AGG.grade_g6(tmp_path, sorted({k[0] for k in ref["T0__G"]}), ref, strict=True)
    assert g["status"] == "STOP" and g["cells"]["T0__G"]["carve"]["status"] == "STOP" and g["cells"]["T0__G"]["stock"]["status"] == "PASS"


def test_agg_strict_flag_follows_the_explicit_d21_list(tmp_path):
    root = tmp_path / "out"
    ref_ = AGG.load_ref()
    d21_world(root, ref_, drop={("T2", "G", "s901006")})
    listed = tmp_path / "d21.txt"
    listed.write_text("".join(f"{s}\n" for s in sorted({k[0] for k in ref_["T0__G"]})))
    assert AGG.main(["agg", "--root", str(root), "--out", str(tmp_path / "r1"), "--sets", "D21", "--boot", "20", "--d21-scenes", str(listed)]) == 3        # the explicit list makes the missing scan a STOP
    assert AGG.main(["agg", "--root", str(root), "--out", str(tmp_path / "r2"), "--sets", "D21", "--boot", "20"]) == 0                                       # without it only the scans present are graded


def test_agg_reads_the_g1_record_of_the_preflight_and_the_report_prints_its_line(tmp_path):
    sys_path = str(Path(__file__).resolve().parent)
    import sys
    if sys_path not in sys.path:
        sys.path.insert(0, sys_path)
    import test_par_size as TS
    from eval import par_size as SZ
    S, P, pins = TS.make_world(tmp_path / "world", ids_by_set={"S285": [f"s990{k:03d}" for k in range(5)], "V95": ["s992200", "s992201"]}, v2=[("S285", "s990004")])
    pre_out = tmp_path / "szout"
    assert SZ.preflight(pre_out, S, P, pins, lambda *a: None, d21_n=2, recipe_policy="v1only") == 0
    root = tmp_path / "out"
    synth_set(root, scenes=5, caps=("T2",), conds=("RF",))
    outd = tmp_path / "rep"
    assert AGG.main(["agg", "--root", str(root), "--out", str(outd), "--sets", "S285", "--boot", "20", "--pre", str(pre_out / "pre")]) == 0
    g = json.loads((outd / "gates.json").read_text())
    assert g["G1"]["recipe_policy"] == "v1only" and g["G1"]["sets"]["S285"]["n_scenes"] == 4 and g["G1"]["sets"]["S285"]["n_out_of_scope_recipe"] == 1 and g["G1"]["sets"]["S285"]["run"]
    md = (outd / "tables.md").read_text()
    assert "G1 (par_sz_pre" in md and "S285: 0 of 4 scenes fail" in md and "1 recipe scenes out of scope under the policy v1only, not part of A6" in md and "V95: 0 of 2 scenes fail" in md
    assert "failed" not in g["G1"]["sets"]["S285"] and "out_of_scope_recipe" not in g["G1"]["sets"]["S285"]                     # the long per-scene lists stay in g1_sz.json
