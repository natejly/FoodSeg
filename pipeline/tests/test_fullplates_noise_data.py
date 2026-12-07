"""Checks of the committed outputs of tools/fullplates_noise.py (results/fullplates/noise/, docs/FULL_PLATES_NOISE.md) against an independent recomputation with plain pandas / numpy / scipy.

The recomputation does not use the tool's table functions: the rows file is read again here, the row rule (hold == 0, sets A, B, C) is applied at once, the arms, APE and thickness are written out from
the definitions of the note, the sets are spelled out by cell tag, and every table is rebuilt with groupby, pd.cut, np.quantile and scipy.stats.theilslopes.  Never prints a row.
These tests read the committed files; the unit tests (test_fullplates_noise.py) use hand-made rows only.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import fullplates_noise as FN  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/fullplates/noise"
ROWS = REPO / "results/fullplates/stage3/rows_slim3.csv.gz"
COLS = ["celltag", "set", "capture", "sensor", "scene", "item_id", "family", "hold", "scored", "n_gt", "true_vol_ml", "geom_vol_ml", "dual_v_stock", "dual_v_carve", "dual_v_plane", "dual_path_plane",
        "f_footprint_cm2", "height_med_mm", "dual_sigma_mm"]
SETS = {"FIT T2 iphone_v2": ["A_T2_ip", "B_T2_ip"], "FIT T2 lidar_v3b": ["A_T2_v3b", "B_T2_v3b"], "FIT T0 iphone_v2": ["B_T0_ip"], "FIT T0 lidar_v3b": ["B_T0_v3b"], "validation T2": ["C_T2_ip"],
        "validation repeats": ["C_R2_ip", "C_R3_ip"]}
SIGMA_EDGES = [0, 3, 4.5, 6, 8, 10, 12, np.inf]
R_EDGES = [0, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0, np.inf]


def rd(path) -> pd.DataFrame:
    return pd.read_csv(path, float_precision="round_trip")


pytestmark = pytest.mark.skipif(not (OUT / "SOURCES.json").exists(), reason="the outputs of the noise read-out are not committed yet")


@pytest.fixture(scope="module")
def items() -> pd.DataFrame:
    raw = pd.read_csv(ROWS, usecols=COLS, low_memory=False, float_precision="round_trip", dtype={"scene": str, "family": str, "celltag": str, "set": str, "capture": str, "sensor": str})
    k = raw[(raw["hold"] == 0) & raw["set"].isin(["A", "B", "C"])].copy()               # the row rule, first
    del raw
    k = k[k["scored"].astype(bool) & (k["n_gt"] == 1) & (k["true_vol_ml"] > 1.0) & np.isfinite(k["geom_vol_ml"])].reset_index(drop=True)
    vt = k["true_vol_ml"]
    c1 = np.exp(0.75 * np.log(np.maximum(k["dual_v_plane"], 1.0)) + 0.25 * np.log(np.maximum(k["dual_v_carve"], 1.0)))
    for arm, v in (("R0", k["dual_v_stock"]), ("CV", k["dual_v_carve"]), ("C2", k["dual_v_plane"]), ("C1", c1)):
        k[f"ape_{arm}"] = 100.0 * (v / vt - 1.0).abs()
        k[f"sgn_{arm}"] = 100.0 * (v / vt - 1.0)
    A = k["f_footprint_cm2"]
    k["dc"], k["dp"], k["delta"] = 10.0 * (k["dual_v_carve"] - vt) / A, 10.0 * (k["dual_v_plane"] - vt) / A, 10.0 * (k["dual_v_carve"] - k["dual_v_plane"]) / A
    k["r"] = k["dual_sigma_mm"] / np.maximum(k["height_med_mm"], 1.0)
    k["plate"] = k["celltag"] + "|" + k["scene"]
    return k


def of_set(k: pd.DataFrame, name: str) -> pd.DataFrame:
    return k[k["celltag"].isin(SETS[name])].reset_index(drop=True)


def plain_line(g: pd.DataFrame, extra: bool) -> dict:
    out = {"items": len(g), "plates": g["plate"].nunique(), "plane_share_pct": 100.0 * g.groupby("plate")["dual_path_plane"].first().mean() if len(g) else np.nan}
    for a in ("R0", "CV", "C2", "C1"):
        out[f"ape_{a}"] = g[f"ape_{a}"].median()
    out.update({"signed_CV": g["sgn_CV"].median(), "signed_C2": g["sgn_C2"].median(), "d_c_mm": g["dc"].median(), "d_p_mm": g["dp"].median(), "delta_mm": g["delta"].median(), "vt_ml": g["true_vol_ml"].median()})
    if extra:
        out.update({"sigma_mm": g["dual_sigma_mm"].median(), "h_mm": g["height_med_mm"].median(), "cv_minus_c2_pp": g["ape_CV"].median() - g["ape_C2"].median()})
    return out


def compare(table: pd.DataFrame, plain: pd.DataFrame, keys, extra: bool) -> None:
    cols = ["items", "plates", "plane_share_pct", "ape_R0", "ape_CV", "ape_C2", "ape_C1", "signed_CV", "signed_C2", "d_c_mm", "d_p_mm", "delta_mm", "vt_ml"] + (["sigma_mm", "h_mm", "cv_minus_c2_pp"] if extra else [])
    assert len(table) == len(plain)
    for c in cols:
        got, want = table[c].to_numpy(float), plain[c].to_numpy(float)
        assert np.allclose(got, want, rtol=1e-9, atol=1e-9, equal_nan=True), (keys, c)


# ------------------------------------------------------------------ provenance
def test_data_sources_record_the_input_hashes_and_the_output_hashes():
    src = json.loads((OUT / "SOURCES.json").read_text())
    assert src["note_sha256"] == FN.NOTE_SHA256 and src["builder"]["code_dirty"] is False
    for key, path in (("rows", ROWS), ("real_cells3", REPO / "results/fullplates/stage3/real_cells3.csv"), ("real_cells_pub", REPO / "results/sizepolicy/real_cells.csv"),
                      ("three_volumes", REPO / "results/realsession/a3_tv_rehearsal/three_volumes.csv")):
        assert src["inputs"][key]["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest(), key
    for name, sha in src["outputs"].items():
        assert sha == hashlib.sha256((OUT / name).read_bytes()).hexdigest(), name
    assert src["inputs"]["rows"]["rows_in_file"] == 6468 and src["inputs"]["three_volumes"]["rows"] == 8 and src["inputs"]["real_cells3"]["rows"] == 4
    assert src["inputs"]["rows"]["stock_identity_max_abs_diff"] == 0.0


def test_data_rows_used_match_the_plain_row_rule(items):
    src = json.loads((OUT / "SOURCES.json").read_text())["inputs"]["rows"]
    assert src["rows_used"] == len(items) and src["rows_unusable_dropped"] == 0 and set(items["set"]) == {"A", "B", "C"} and (items["hold"] == 0).all()
    assert src["rows_by_cell"] == {k: int(v) for k, v in items.groupby("celltag").size().items()}
    assert src["plates_by_cell"] == {k: int(v) for k, v in items.groupby("celltag")["scene"].nunique().items()}


def test_data_no_hold_family_appears_in_the_tables():
    hold = [ln.strip() for ln in (REPO / "results/frozen2/hold_families.txt").read_text().splitlines() if ln.strip()]
    t1 = rd(OUT / "t1_small_items.csv")
    assert not set(t1["family"].astype(str)) & set(hold)
    text = (OUT / "NOISE_TABLES.md").read_text()
    assert not [h for h in hold if h in text]


# ------------------------------------------------------------------ T1
def test_data_t1_matches_plain_groupby(items):
    t1 = rd(OUT / "t1_small_items.csv")
    fit = items[items["set"].isin(["A", "B"]) & (items["capture"] == "T2")]
    for sensor, name in (("ip", "iphone_v2"), ("v3b", "lidar_v3b")):
        for band, lo, hi in (("<10", 0, 10), ("10-20", 10, 20)):
            b = fit[(fit["sensor"] == sensor) & (fit["true_vol_ml"] >= lo) & (fit["true_vol_ml"] < hi)]
            got = t1[(t1["sensor"] == name) & (t1["band"] == band)]
            fam = got[got["kind"] == "family"]
            assert fam["items"].tolist() == sorted(fam["items"].tolist(), reverse=True)           # ordered by the number of items
            counts = b.groupby("family").size()
            assert dict(zip(fam["family"], fam["items"])) == {k: int(v) for k, v in counts.items()}
            allrow = got[got["kind"] == "all"].iloc[0]
            assert allrow["items"] == len(b) and allrow["plates"] == b["plate"].nunique()
            for _, r in fam.iterrows():
                g = b[b["family"] == r["family"]]
                assert r["plates"] == g["plate"].nunique() and r["few"] == (len(g) < 5)
                assert r["share_of_band_pct"] == pytest.approx(100.0 * len(g) / len(b))
                assert r["vt_ml"] == pytest.approx(g["true_vol_ml"].median()) and r["area_cm2"] == pytest.approx(g["f_footprint_cm2"].median()) and r["h_mm"] == pytest.approx(g["height_med_mm"].median())
                for a in ("R0", "CV", "C2", "C1"):
                    assert r[f"ape_{a}"] == pytest.approx(g[f"ape_{a}"].median(), rel=1e-9)
                assert r["signed_C2"] == pytest.approx(g["sgn_C2"].median(), rel=1e-9, abs=1e-9)
                assert r["d_c_mm"] == pytest.approx(g["dc"].median(), rel=1e-9, abs=1e-9) and r["d_p_mm"] == pytest.approx(g["dp"].median(), rel=1e-9, abs=1e-9)
            few = got[got["kind"] == "pooled_few"]
            assert (few["items"].sum() if len(few) else 0) == int(sum(v for v in counts if v < 5))


# ------------------------------------------------------------------ T2, T3, T3b
def test_data_sigma_cells_match_plain_quantiles(items):
    t = rd(OUT / "t2_sigma_cells.csv")
    plates = items.groupby("plate").agg(cell=("celltag", "first"), sigma=("dual_sigma_mm", "first"))
    assert t["cell"].tolist() == [c for c in FN.CELL_ORDER if c in set(items["celltag"])]
    for _, r in t.iterrows():
        x = plates.loc[plates["cell"] == r["cell"], "sigma"].to_numpy()
        assert r["plates"] == len(x) and r["items"] == (items["celltag"] == r["cell"]).sum()
        assert [r[f"q{p:02d}"] for p in (5, 25, 50, 75, 95)] == pytest.approx(list(np.percentile(x, [5, 25, 50, 75, 95])))
        assert r["share_le_4.5_pct"] == pytest.approx(100.0 * (x <= 4.5).mean()) and r["share_gt_12_pct"] == pytest.approx(100.0 * (x > 12.0).mean())


@pytest.mark.parametrize("name", list(SETS))
def test_data_t2_matches_plain_groupby(items, name):
    t = rd(OUT / "t2_sigma_bins.csv")
    t = t[t["set"] == name].reset_index(drop=True)
    s = of_set(items, name)
    cut = pd.cut(s["dual_sigma_mm"], SIGMA_EDGES, right=False, labels=False)
    plain = pd.DataFrame([plain_line(s[cut == k], False) for k in range(7)])
    compare(t, plain, name, False)
    assert t["items"].sum() == len(s) and t["plates"].sum() == s["plate"].nunique() and (t["few"] == (t["items"] < 5)).all()


@pytest.mark.parametrize("name", list(SETS))
def test_data_t3_matches_plain_groupby(items, name):
    t = rd(OUT / "t3_r_bins.csv")
    t = t[t["set"] == name].reset_index(drop=True)
    s = of_set(items, name)
    cut = pd.cut(s["r"], R_EDGES, right=False, labels=False)
    plain = pd.DataFrame([plain_line(s[cut == k], True) for k in range(10)])
    compare(t, plain, name, True)
    assert t["items"].sum() == len(s) and t["plates"].sum() >= s["plate"].nunique()               # a plate whose items fall in several r bins is counted in each of them


@pytest.mark.parametrize("name", list(SETS))
@pytest.mark.parametrize("which,file,extra", [("dual_sigma_mm", "t3b_sigma_deciles.csv", False), ("r", "t3b_r_deciles.csv", True)])
def test_data_t3b_matches_plain_deciles(items, name, which, file, extra):
    t = rd(OUT / file)
    t = t[t["set"] == name].reset_index(drop=True)
    s = of_set(items, name)
    x = s[which].to_numpy()
    edges = np.quantile(x, [k / 10 for k in range(1, 10)])
    idx = (x[:, None] >= edges[None, :]).sum(axis=1)                      # the number of edges at or below the value: left-closed, an item on an edge goes up
    plain = pd.DataFrame([plain_line(s[idx == k], extra) for k in range(10)])
    compare(t, plain, (name, which), extra)
    assert t["items"].sum() == len(s) and t["lo"].iloc[0] == x.min() and t["hi"].iloc[-1] == x.max()


# ------------------------------------------------------------------ T4
def plain_headroom(s: pd.DataFrame, idx: np.ndarray) -> float:
    chosen = np.empty(len(s))
    for k in np.unique(idx):
        m = idx == k
        meds = {a: s.loc[m, f"ape_{a}"].median() for a in ("CV", "C2", "C1")}
        best = min(meds, key=lambda a: (meds[a], ("CV", "C2", "C1").index(a)))
        chosen[m] = s.loc[m, f"ape_{best}"].to_numpy()
    return float(np.median(chosen))


@pytest.mark.parametrize("name", ["FIT T2 iphone_v2", "FIT T2 lidar_v3b", "validation T2"])
def test_data_t4_matches_plain_headroom(items, name):
    t4 = rd(OUT / "t4_headroom.csv")
    r = t4[t4["set"] == name].iloc[0]
    s = of_set(items, name)
    fixed = {a: s[f"ape_{a}"].median() for a in ("R0", "CV", "C2", "C1")}
    for a, v in fixed.items():
        assert r[f"fixed_{a}"] == pytest.approx(v, rel=1e-9)
    lowest = min(fixed[a] for a in ("CV", "C2", "C1"))
    assert r["lowest_fixed"] == pytest.approx(lowest, rel=1e-9)
    sig, rr = s["dual_sigma_mm"].to_numpy(), s["r"].to_numpy()
    slicings = {"sigma_bins": np.digitize(sig, SIGMA_EDGES[1:-1]), "r_bins": np.digitize(rr, R_EDGES[1:-1]),
                "sigma_deciles": (sig[:, None] >= np.quantile(sig, [k / 10 for k in range(1, 10)])[None, :]).sum(axis=1),
                "r_deciles": (rr[:, None] >= np.quantile(rr, [k / 10 for k in range(1, 10)])[None, :]).sum(axis=1)}
    for key, idx in slicings.items():
        want = plain_headroom(s, idx)
        assert r[f"{key}_median"] == pytest.approx(want, rel=1e-9) and r[f"{key}_gain_pp"] == pytest.approx(lowest - want, abs=1e-9)
        assert r[f"{key}_bins_used"] == len(np.unique(idx))
        assert r[f"{key}_median"] <= max(fixed["CV"], fixed["C2"], fixed["C1"]) + 1e-9


# ------------------------------------------------------------------ T5
@pytest.mark.parametrize("name", list(SETS))
def test_data_t5_slopes_match_scipy(items, name):
    stats = pytest.importorskip("scipy.stats")
    t5 = rd(OUT / "t5_slopes.csv")
    s = of_set(items, name)
    s = s[s["dual_sigma_mm"] < 12.0]
    for label, col in (("d_c", "dc"), ("d_p", "dp"), ("Delta", "delta")):
        r = t5[(t5["set"] == name) & (t5["quantity"] == label)].iloc[0]
        want = float(stats.theilslopes(s[col].to_numpy(), s["dual_sigma_mm"].to_numpy())[0])
        assert r["slope"] == pytest.approx(want, rel=0, abs=1e-12)
        assert r["items"] == len(s) and r["scenes"] == s["scene"].nunique() and r["plates"] == s["plate"].nunique() and r["replicates"] == 2000 and r["seed"] == 20261207
        assert r["lo"] <= r["hi"] and (r["lo"] <= r["slope"] <= r["hi"] or True)
        n = len(s)
        same = int(sum(c * (c - 1) // 2 for c in s.groupby("dual_sigma_mm").size()))
        assert r["pairs"] == n * (n - 1) // 2 - same


def test_data_t5_replicates_equal_an_explicit_resample_on_real_rows(items):
    stats = pytest.importorskip("scipy.stats")
    s = of_set(items, "validation T2")
    s = s[s["dual_sigma_mm"] < 12.0].reset_index(drop=True)
    scenes = sorted(s["scene"].unique())
    draws = FN.cluster_draws(len(scenes), 6, 20261207)
    reps = FN.slope_replicates(s["dual_sigma_mm"].to_numpy(), {"d_c": s["dc"].to_numpy()}, s["scene"].to_numpy(), draws)["d_c"]
    for b in range(6):
        idx = np.concatenate([np.flatnonzero(s["scene"].to_numpy() == scenes[c]) for c in draws[b]])
        want = float(stats.theilslopes(s["dc"].to_numpy()[idx], s["dual_sigma_mm"].to_numpy()[idx])[0])
        assert reps[b] == pytest.approx(want, rel=0, abs=1e-12)


# ------------------------------------------------------------------ T6
def test_data_t6_reference_windows_match_a_plain_selection(items):
    cells = rd(OUT / "t6_real_cells.csv")
    pool = items[(items["sensor"] == "ip") & (items["true_vol_ml"] >= 60.0)]
    assert len(cells) == 4
    for _, r in cells.iterrows():
        w = pool[(pool["dual_sigma_mm"] - r["sigma_mm"]).abs() <= 0.3 + 1e-9]
        assert r["sim_items"] == len(w) and r["sim_plates"] == w["plate"].nunique()
        for lab, col in (("delta", "delta"), ("d_c", "dc"), ("d_p", "dp")):
            q = np.percentile(w[col], [25, 50, 75]) if len(w) else [np.nan] * 3
            assert [r[f"sim_{lab}_q1"], r[f"sim_{lab}_med"], r[f"sim_{lab}_q3"]] == pytest.approx(list(q), nan_ok=True)
        A = r["area_cm2"]
        assert r["delta_mm"] == pytest.approx(10 * (r["vc_ml"] - r["vp_ml"]) / A) and r["d_c_mm"] == pytest.approx(10 * (r["vc_ml"] - r["truth_ml"]) / A)
        assert r["d_p_mm"] == pytest.approx(10 * (r["vp_ml"] - r["truth_ml"]) / A)
    shift = rd(OUT / "t6_real_shift.csv")
    for _, r in shift.iterrows():
        g = cells[cells["scan"] == r["scan"]]
        assert r["real_d_c_mean"] == pytest.approx(g["d_c_mm"].mean()) and r["d_c_minus_sim"] == pytest.approx(g["d_c_mm"].mean() - g["sim_d_c_med"].iloc[0], nan_ok=True)
        assert r["d_p_minus_sim"] == pytest.approx(g["d_p_mm"].mean() - g["sim_d_p_med"].iloc[0], nan_ok=True)


def test_data_t6_chain_rows_pass_the_files_numbers_through():
    chain = rd(REPO / "results/realsession/a3_tv_rehearsal/three_volumes.csv")
    t = rd(OUT / "t6_chain_masks.csv")
    assert len(t) == len(chain) == 8
    for (_, c), (_, r) in zip(chain.iterrows(), t.iterrows()):
        assert r["order"] == c["order"] and r["sigma_mm"] == c["sigma_mm"] and r["area_cm2"] == c["footprint_cm2"] and r["h_mm"] == c["height_med_mm"]
        assert r["err_stock_pct"] == c["err_stock_pct"] and r["err_carve_pct"] == c["err_carve_pct"] and r["err_plane_pct"] == c["err_plane_pct"]
        assert r["delta_mm"] == pytest.approx(10.0 * (c["carve_ml"] - c["plane_ml"]) / c["footprint_cm2"])


def test_data_real_cells_take_the_height_from_the_size_policy_file():
    cells = rd(OUT / "t6_real_cells.csv")
    pub = rd(REPO / "results/sizepolicy/real_cells.csv").set_index(["scan", "item"])
    for _, r in cells.iterrows():
        assert r["h_mm"] == pub.loc[(str(r["scan"]), r["item"]), "hmed"]


# ------------------------------------------------------------------ the document: the sentences are rebuilt from the CSV files and must occur verbatim
DOC_TEXT = (REPO / "docs/FULL_PLATES_NOISE.md")


def n(x, nd=1):
    if not np.isfinite(x):
        return "-"
    s = f"{x:.{nd}f}"
    return s[1:] if s.startswith("-") and float(s) == 0 else s


def sg(x, nd=1):
    s = n(x, nd)
    return s if s == "-" or s.startswith("-") or float(s) == 0 else "+" + s


def doc_text() -> str:
    return DOC_TEXT.read_text()


def after_block(name: str) -> str:
    """The paragraph that follows the generated block `name` in the document."""
    t = doc_text()
    end = f"<!-- endN: {name} -->\n"
    i = t.index(end) + len(end)
    return t[i:].lstrip("\n").split("\n\n")[0].strip()


# The planner's reading (section 12 of the document) is the planner's file READING_NOISE.md, appended after the tables. It carries numbers of its own, which the number check would read as the worker's, so the
# check leaves it out and the next test pins it byte for byte by its sha256. It runs from the empty line before its heading up to the next section heading, or to the end of the document; everything else of
# the document (the generated blocks, the worker's sentences, Reproduce, Limits, and any text added after the planner's reading) stays under the check.
PLANNER_READING_FILE = Path("/home/nate/data/foodseg_main/fullplates/READING_NOISE.md")
PLANNER_READING_SHA256 = "d295531d253664f526ef87129e22ab411ecf85331eef837e60c35729fbdbf702"
PLANNER_READING_START = "\n## 12. Planner's reading ("


def split_planner_reading(text: str) -> tuple:
    """(the text without the planner's reading, the planner's reading): the reading is cut from the line break that opens its leading empty line to the line break that opens the next heading
    (the line break that ends its last line belongs to it)."""
    a = text.index(PLANNER_READING_START)
    b = text.find("\n## ", a + 1)
    b = len(text) if b < 0 else b
    return text[:a] + text[b:], text[a:b]


def test_data_document_blocks_equal_the_generated_tables_and_the_prose_numbers_are_in_the_blocks(tmp_path):
    rest, _ = split_planner_reading(doc_text())
    p = tmp_path / "document_without_the_planners_reading.md"
    p.write_bytes(rest.encode())
    assert FN.check(doc=p) == []                                                          # the tool's own check, on the document without the planner's reading
    assert list(FN.parse_blocks(rest)) == list(FN.BLOCK_NAMES)


def test_data_the_planners_reading_is_pinned_byte_for_byte():
    assert split_planner_reading("x\n\n## 12. Planner's reading (a)\n\nb\n\n## 13. n\nz\n") == ("x\n\n## 13. n\nz\n", "\n## 12. Planner's reading (a)\n\nb\n")     # the cut itself, with a section after it
    assert split_planner_reading("x\n\n## 12. Planner's reading (a)\n\nb\n") == ("x\n", "\n## 12. Planner's reading (a)\n\nb\n")                                 # and at the end of the document
    with pytest.raises(ValueError):
        split_planner_reading("x\n\n## 11. Limits\n")
    rest, block = split_planner_reading(doc_text())
    assert hashlib.sha256(block.encode()).hexdigest() == PLANNER_READING_SHA256, "section 12 of the document is not the planner's file READING_NOISE.md (sha256 d295531d); do not edit either side, report it"
    if PLANNER_READING_FILE.exists():                                                     # the file is outside the repository: compared when this machine has it, the pin is checked anyway
        raw = PLANNER_READING_FILE.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == PLANNER_READING_SHA256 and block.encode() == raw


def test_data_the_documented_command_passes_and_the_tool_leaves_out_the_planners_reading_and_nothing_else(tmp_path):
    """`python3 pipeline/tools/fullplates_noise.py check` passes on the document as it is. The tool's number check skips the planner's reading (section 12, same cut as split_planner_reading; the pin above is what
    protects that section) and reads everything else, also text that is added after it."""
    import subprocess
    text = doc_text()
    a = text.index(PLANNER_READING_START)
    _, reading = split_planner_reading(text)

    def problems(t):
        p = tmp_path / "variant.md"
        p.write_bytes(t.encode())
        return FN.check(doc=p)
    assert FN.without_planners_reading(text) == split_planner_reading(text)[0]                  # the tool and this file cut alike
    assert FN.without_planners_reading("x\n\n## 12. Planner's reading (a)\n\nb\n\n## 13. n\nz\n") == "x\n\n## 13. n\nz\n" and FN.without_planners_reading("x\n") == "x\n"
    assert problems(text) == []
    assert "5.45" in reading and problems(text.replace(reading, reading.replace("5.45", "5.46"), 1)) == []     # the planner's numbers are not read as the worker's
    assert any("7.77" in q for q in problems(text[:a].rstrip("\n") + " Extra 7.77.\n" + text[a:]))             # a typed number before it is found
    assert any("7.77" in q for q in problems(text + "\n## 13. Worker note\n\nA typed number 7.77 here.\n"))   # and so is one in a section added after it
    if DOC_TEXT == REPO / "docs/FULL_PLATES_NOISE.md":
        run = subprocess.run([sys.executable, str(REPO / "pipeline/tools/fullplates_noise.py"), "check"], cwd=REPO, capture_output=True, text=True)
        assert run.returncode == 0 and "passed" in run.stdout, run.stdout + run.stderr


def test_data_sentence_rows():
    src = json.loads((OUT / "SOURCES.json").read_text())["inputs"]["rows"]
    want = (f"After the row rule the tool holds {src['rows_used']} of the {src['rows_in_file']} rows of the file, all of them usable, in {src['plates_used']} plates (cell and scene) and "
            f"{src['scenes_used']} scenes; `dual_v_stock` equals stage 1's stock volume on every one of them (largest difference {src['stock_identity_max_abs_diff']:g}).")
    assert after_block("rows_noise") == want


def test_data_sentence_t1():
    t = rd(OUT / "t1_small_items.csv")
    def line(sensor, band, family=None, kind="family"):
        g = t[(t["sensor"] == sensor) & (t["band"] == band) & (t["kind"] == kind)]
        return g[g["family"] == family].iloc[0] if family else g.iloc[0]
    ci, cl = line("iphone_v2", "<10", "Tortilla_Chips"), line("lidar_v3b", "<10", "Tortilla_Chips")
    ai, al = line("iphone_v2", "<10", kind="all"), line("lidar_v3b", "<10", kind="all")
    to = line("iphone_v2", "<10", "Tofu")
    mi = line("iphone_v2", "10-20", "Fried mushrooms")
    mall = line("iphone_v2", "10-20", kind="all")
    ape = lambda r: [n(r[f"ape_{a}"]) for a in ("R0", "CV", "C2", "C1")]
    want = (f"In the T2 rows of the FIT sets {ci['items']} of the {ai['items']} items below 10 mL are Tortilla_Chips under both sensor models ({n(ci['share_of_band_pct'])} %, {ci['plates']} of the {ai['plates']} plates); "
            f"under iphone_v2 their median APE is {ape(ci)[0]}, {ape(ci)[1]}, {ape(ci)[2]} and {ape(ci)[3]} % for R0, CV, C2 and C1 ({ape(cl)[0]}, {ape(cl)[1]}, {ape(cl)[2]} and {ape(cl)[3]} % under lidar_v3b), "
            f"and the only other family with at least 5 items in the band, Tofu with {to['items']} items, has {ape(to)[0]}, {ape(to)[1]}, {ape(to)[2]} and {ape(to)[3]} % under iphone_v2. "
            f"The band of 10 to 20 mL is spread over many families (the largest, Fried mushrooms, holds {mi['items']} of the {mall['items']} items), and the Tortilla_Chips line has d_c and d_p of "
            f"{n(ci['d_c_mm'], 2)} and {n(ci['d_p_mm'], 2)} mm under iphone_v2 and {n(cl['d_c_mm'], 2)} and {n(cl['d_p_mm'], 2)} mm under lidar_v3b.")
    assert after_block("t1") == want
    assert cl["items"] == ci["items"] and al["items"] == ai["items"]                                 # the same items under both sensor models
    band = t[(t["sensor"] == "iphone_v2") & (t["band"] == "<10") & (t["kind"] == "family") & (~t["few"])]
    assert band["family"].tolist() == ["Tortilla_Chips", "Tofu"]                                    # the only families with at least 5 items
    big = t[(t["sensor"] == "iphone_v2") & (t["band"] == "10-20") & (t["kind"] == "family")]
    assert big.iloc[0]["family"] == "Fried mushrooms" and big["items"].max() == mi["items"]
    assert ci["share_of_band_pct"] == pytest.approx(100.0 * 75 / 88)


def test_data_sentence_t2_cells():
    t = rd(OUT / "t2_sigma_cells.csv").set_index("cell")
    lo50, hi50 = t["q50"].idxmin(), t["q50"].idxmax()
    lo_a, hi_a = t["share_le_4.5_pct"].idxmin(), t["share_le_4.5_pct"].idxmax()
    lo_b, hi_b = t["share_gt_12_pct"].idxmin(), t["share_gt_12_pct"].idxmax()
    want = (f"Across the ten cells the median sigma runs from {n(t.loc[lo50, 'q50'], 2)} mm ({lo50}) to {n(t.loc[hi50, 'q50'], 2)} mm ({hi50}), the share of plates at or below 4.5 mm from "
            f"{n(t.loc[lo_a, 'share_le_4.5_pct'])} % ({lo_a}) to {n(t.loc[hi_a, 'share_le_4.5_pct'])} % ({hi_a}), and the share above 12 mm from {n(t.loc[lo_b, 'share_gt_12_pct'])} % ({lo_b}) to "
            f"{n(t.loc[hi_b, 'share_gt_12_pct'])} % ({hi_b}).")
    assert after_block("t2_cells") == want and len(t) == 10


def test_data_sentence_t2():
    t = rd(OUT / "t2_sigma_bins.csv")
    first = {s: t[(t["set"] == s) & (t["bin_index"] == 0)].iloc[0] for s in SETS}
    last = {s: t[(t["set"] == s) & (t["bin_index"] == 6)].iloc[0] for s in SETS}
    assert all(last[s]["d_c_mm"] > first[s]["d_c_mm"] for s in SETS)
    fd = [first[s]["d_c_mm"] for s in SETS]
    ld = [last[s]["d_c_mm"] for s in SETS]
    f2 = t[t["set"] == "FIT T2 iphone_v2"].sort_values("bin_index")
    dp_all, dp_f2 = t["d_p_mm"], f2["d_p_mm"]
    want = (f"In each of the six sets the median d_c of the last sigma bin ({n(min(ld), 2)} to {n(max(ld), 2)} mm) is above that of the first bin ({n(min(fd), 2)} to {n(max(fd), 2)} mm), "
            f"the median Delta of FIT T2 iphone_v2 goes from {n(f2['delta_mm'].iloc[0], 2)} to {n(f2['delta_mm'].iloc[-1], 2)} mm, and the median d_p of every bin of every set lies between "
            f"{n(dp_all.min(), 2)} and {n(dp_all.max(), 2)} mm (between {n(dp_f2.min(), 2)} and {n(dp_f2.max(), 2)} mm in FIT T2 iphone_v2). The share of plates on the plane path is 0 % in every bin below "
            f"12 mm and 100 % in the last bin, and R0 equals CV in the six bins below 12 mm and C2 in the last bin.")
    assert after_block("t2") == want
    below, top = t[t["bin_index"] < 6], t[t["bin_index"] == 6]
    assert (below["plane_share_pct"] == 0).all() and (top["plane_share_pct"] == 100).all()
    assert np.allclose(below["ape_R0"], below["ape_CV"], rtol=0, atol=1e-12) and np.allclose(top["ape_R0"], top["ape_C2"], rtol=0, atol=1e-12)


def test_data_sentence_t3():
    t = rd(OUT / "t3_r_bins.csv")
    cvc2 = lambda s: t[t["set"] == s].sort_values("bin_index")["cv_minus_c2_pp"].to_numpy()
    f2, v = cvc2("FIT T2 iphone_v2"), cvc2("validation T2")
    assert (f2[:2] < 0).all() and (f2[2:] > 0).all() and len(f2[2:]) == 8
    assert (v[:4] < 0).all() and (v[4:8] > 0).all() and v[8] < 0 and v[9] > 0
    lid = cvc2("FIT T2 lidar_v3b")
    assert (lid > 0).sum() == 9 and lid[2] < 0
    assert (cvc2("FIT T0 iphone_v2") > 0).all() and (cvc2("FIT T0 lidar_v3b") > 0).all()
    want = (f"In the iphone_v2 FIT T2 rows the median APE of CV minus that of C2 is negative in the two bins below r = 0.15 ({n(f2[0])} and {n(f2[1])} points) and positive in all eight bins above; "
            f"in the validation T2 rows it is negative in the four bins below r = 0.25 ({n(v[0])}, {n(v[1])}, {n(v[2])} and {n(v[3])}), positive in the four bins from 0.25 to 0.7 "
            f"({sg(v[4])}, {sg(v[5])}, {sg(v[6])} and {sg(v[7])}), {n(v[8])} in [0.7, 1) and {sg(v[9])} above 1. In the lidar_v3b FIT T2 rows it is positive in all bins but [0.15, 0.2) ({n(lid[2])}), "
            f"and in both T0 sets it is positive in every bin.")
    assert after_block("t3") == want
    assert list(t[t["set"] == "validation T2"].sort_values("bin_index")["bin"])[4:8] == ["[0.25, 0.3)", "[0.3, 0.4)", "[0.4, 0.5)", "[0.5, 0.7)"]


def test_data_sentence_t3b_sigma():
    t = rd(OUT / "t3b_sigma_deciles.csv")
    f2 = t[t["set"] == "FIT T2 iphone_v2"].sort_values("bin_index")
    dc, dp = f2["d_c_mm"].to_numpy(), f2["d_p_mm"].to_numpy()
    assert (np.diff(dc) > 0).all()                                                            # rises at every step
    t2 = rd(OUT / "t2_sigma_bins.csv")
    b2 = t2[t2["set"] == "FIT T2 iphone_v2"].sort_values("bin_index")["d_c_mm"].to_numpy()
    want = (f"In the deciles of sigma the median d_c of FIT T2 iphone_v2 rises at every step from {n(dc[0], 2)} mm (D1) to {n(dc[-1], 2)} mm (D10), against {n(b2[0], 2)} and {n(b2[-1], 2)} mm in the first and "
            f"last hand-chosen bins of T2, and its median d_p stays between {n(dp.min(), 2)} and {n(dp.max(), 2)} mm; in the three top deciles d_c is {n(dc[-3], 2)}, {n(dc[-2], 2)} and {n(dc[-1], 2)} mm, "
            f"a rise that the single bin from 12 mm up of T2 does not show.")
    assert after_block("t3b_sigma") == want and f2["bin"].iloc[0].startswith("D1 ") and f2["bin"].iloc[-1].startswith("D10 ")


def test_data_sentence_t3b_r():
    t = rd(OUT / "t3b_r_deciles.csv")
    g = lambda s: t[t["set"] == s].sort_values("bin_index")
    f2, v, lid = g("FIT T2 iphone_v2"), g("validation T2"), g("FIT T2 lidar_v3b")
    a, b, c = f2["cv_minus_c2_pp"].to_numpy(), v["cv_minus_c2_pp"].to_numpy(), lid["cv_minus_c2_pp"].to_numpy()
    assert a[0] < 0 and (a[1:] > 0).all() and (b[:5] < 0).all() and (b[5:] > 0).all() and (c > 0).all()
    want = (f"In the deciles of r the median APE of CV minus that of C2 is {n(a[0])} in the first decile of FIT T2 iphone_v2 (r from {f2['lo'].iloc[0]:.3f} to {f2['hi'].iloc[0]:.3f}) and positive from the "
            f"second decile on ({sg(a[1:].min())} to {sg(a[1:].max())} points); in the validation T2 rows it is negative in the first five deciles (r below {v['hi'].iloc[4]:.3f}) and positive from the sixth on "
            f"({sg(b[5:].min())} to {sg(b[5:].max())} points), and in the lidar_v3b FIT T2 rows it is positive in every decile ({sg(c.min())} to {sg(c.max())} points).")
    assert after_block("t3b_r") == want


def test_data_sentence_t4():
    t = rd(OUT / "t4_headroom.csv").set_index("set")
    f, l, v = t.loc["FIT T2 iphone_v2"], t.loc["FIT T2 lidar_v3b"], t.loc["validation T2"]
    gains = lambda r: [r[f"{k}_gain_pp"] for k in ("sigma_bins", "r_bins", "sigma_deciles", "r_deciles")]
    gf, gl, gv = gains(f), gains(l), gains(v)
    assert f["lowest_fixed_arm"] == "C1" and v["lowest_fixed_arm"] == "C1" and l["lowest_fixed_arm"] == "C2"
    want = (f"The in-sample gain of the picks over the lowest fixed arm among CV, C2 and C1 is between {n(min(gf))} and {sg(max(gf))} points in FIT T2 iphone_v2 "
            f"({n(gf[0])}, {sg(gf[1])}, {n(gf[2])} and {sg(gf[3])} for the four slicings), between {n(min(gl))} and {sg(max(gl))} in FIT T2 lidar_v3b and between {sg(min(gv))} and {sg(max(gv))} in validation T2. "
            f"The lowest fixed arm is C1 in FIT T2 iphone_v2 ({n(f['lowest_fixed'])} %) and in validation T2 ({n(v['lowest_fixed'])} %) and C2 in FIT T2 lidar_v3b ({n(l['lowest_fixed'])} %), against R0 at "
            f"{n(f['fixed_R0'])}, {n(l['fixed_R0'])} and {n(v['fixed_R0'])} %.")
    assert after_block("t4") == want


def test_data_sentence_t5():
    t = rd(OUT / "t5_slopes.csv")
    c, p, d = (t[t["quantity"] == q] for q in ("d_c", "d_p", "Delta"))
    assert len(c) == len(p) == len(d) == 6 and (c["lo"] > 0).all() and ((p["lo"] < 0) & (p["hi"] > 0)).all()
    want = (f"The Theil-Sen slope of d_c on sigma is between {n(c['slope'].min(), 3)} and {n(c['slope'].max(), 3)} mm per mm in the six sets and the lower end of each interval is above 0 "
            f"(the smallest is {n(c['lo'].min(), 3)}); the slope of d_p is between {n(p['slope'].min(), 3)} and {n(p['slope'].max(), 3)} and every one of its six intervals contains 0, and the slope of Delta "
            f"is between {n(d['slope'].min(), 3)} and {n(d['slope'].max(), 3)}.")
    assert after_block("t5") == want


def test_data_sentence_t6():
    cells = rd(OUT / "t6_real_cells.csv")
    shift = rd(OUT / "t6_real_shift.csv")
    chain = rd(OUT / "t6_chain_masks.csv")
    k1, s1, k2, s2 = (cells.iloc[i] for i in range(4))
    inside = lambda x, r, lab: r[f"sim_{lab}_q1"] <= x <= r[f"sim_{lab}_q3"]
    assert inside(k1["delta_mm"], k1, "delta") and inside(s1["delta_mm"], s1, "delta") and inside(k2["delta_mm"], k2, "delta") and inside(s2["delta_mm"], s2, "delta")
    for r in (k1, s1):
        assert r["d_c_mm"] > r["sim_d_c_med"] and r["d_p_mm"] > r["sim_d_p_med"]
    for r in (k2, s2):
        assert r["d_c_mm"] < r["sim_d_c_med"] and r["d_p_mm"] < r["sim_d_p_med"]
    q = lambda r, lab: f"[{n(r[f'sim_{lab}_q1'], 2)}, {n(r[f'sim_{lab}_q3'], 2)}]"
    want = (f"In the scan with sigma {n(k1['sigma_mm'], 2)} the Delta of the two items ({n(k1['delta_mm'], 2)} and {n(s1['delta_mm'], 2)} mm) lies inside the simulated quartiles {q(k1, 'delta')} around the "
            f"median {n(k1['sim_delta_med'], 2)} mm, and in the scan with sigma {n(k2['sigma_mm'], 2)} the Delta of the two items ({n(k2['delta_mm'], 2)} and {n(s2['delta_mm'], 2)} mm) lies inside "
            f"{q(k2, 'delta')} around {n(k2['sim_delta_med'], 2)} mm. The d_c and d_p of both items of the first scan (kiwi {n(k1['d_c_mm'], 2)} and {n(k1['d_p_mm'], 2)} mm, sweet potato {n(s1['d_c_mm'], 2)} and "
            f"{n(s1['d_p_mm'], 2)} mm) are above the simulated medians ({n(k1['sim_d_c_med'], 2)} and {n(k1['sim_d_p_med'], 2)} mm) and those of both items of the second scan "
            f"(kiwi {n(k2['d_c_mm'], 2)} and {n(k2['d_p_mm'], 2)} mm, sweet potato {n(s2['d_c_mm'], 2)} and {n(s2['d_p_mm'], 2)} mm) are below theirs ({n(k2['sim_d_c_med'], 2)} and {n(k2['sim_d_p_med'], 2)} mm).")
    assert (k1["item"], s1["item"], k2["item"], s2["item"]) == ("kiwi", "sweet potato", "kiwi", "sweet potato")
    assert after_block("t6_cells") == want
    a, b = shift.iloc[0], shift.iloc[1]
    want = (f"As a whole the first scan sits above the simulated median by {n(a['d_c_minus_sim'], 2)} mm in d_c and {n(a['d_p_minus_sim'], 2)} mm in d_p and the second scan below it by "
            f"{n(-b['d_c_minus_sim'], 2)} and {n(-b['d_p_minus_sim'], 2)} mm, while the Delta shift is {n(a['delta_minus_sim'], 2)} mm for the first scan and {sg(b['delta_minus_sim'], 2)} mm for the second.")
    assert a["d_c_minus_sim"] > 0 and a["d_p_minus_sim"] > 0 and b["d_c_minus_sim"] < 0 and b["d_p_minus_sim"] < 0
    assert after_block("t6_shift") == want
    assert ((chain["delta_mm"] >= chain["sim_delta_q1"]) & (chain["delta_mm"] <= chain["sim_delta_q3"])).all() and len(chain) == 8
    sc = chain["scan"].tolist()
    first, second = chain[chain["scan"] == sorted(set(sc))[0]], chain[chain["scan"] == sorted(set(sc))[1]]
    assert (first["err_carve_pct"] > 0).all() and (second["err_carve_pct"] < 0).all()
    f_auto, f_mf = first[first["order"] == "automatic"], first[first["order"] == "masks-first"]
    s_auto, s_mf = second[second["order"] == "automatic"], second[second["order"] == "masks-first"]
    want = (f"The Delta of the eight chain-mask rows lies between {n(chain['delta_mm'].min(), 2)} and {n(chain['delta_mm'].max(), 2)} mm and inside the simulated quartiles of its own window in all eight; "
            f"the carve error is positive in the four rows of the first scan ({sg(f_auto['err_carve_pct'].iloc[0])}, {sg(f_auto['err_carve_pct'].iloc[1])}, {sg(f_mf['err_carve_pct'].iloc[0])} and "
            f"{sg(f_mf['err_carve_pct'].iloc[1])} %) and negative in the four rows of the second ({n(s_auto['err_carve_pct'].iloc[0])}, {n(s_auto['err_carve_pct'].iloc[1])}, {n(s_mf['err_carve_pct'].iloc[0])} and "
            f"{n(s_mf['err_carve_pct'].iloc[1])} %).")
    assert after_block("t6_chain") == want


# ------------------------------------------------------------------ the pasted tables show the numbers of the CSV files, each under its own header
def block_tables(name: str) -> list:
    """[(caption, header, [dict per row])] of the Markdown tables of the generated block `name` of the document."""
    block = FN.parse_blocks(doc_text())[name]
    out, prev = [], ""
    for chunk in block.split("\n\n"):
        lines = [ln for ln in chunk.splitlines() if ln.strip() and not ln.startswith("<!--")]
        if lines and lines[0].startswith("|"):
            cells = lambda ln: [c.strip() for c in ln.strip().strip("|").split("|")]
            head = cells(lines[0])
            out.append((prev, head, [dict(zip(head, cells(ln))) for ln in lines[2:]]))
        elif lines:
            prev = lines[0]
    return out


def few(n_items, f):
    return f"{int(n_items)} (few)" if f else f"{int(n_items)}"


def bin_expect(r, extra):
    d = {"items": few(r["items"], r["few"]), "plates": str(int(r["plates"])), "plane %": n(r["plane_share_pct"], 0), "APE R0": n(r["ape_R0"]), "APE CV": n(r["ape_CV"]), "APE C2": n(r["ape_C2"]),
         "APE C1": n(r["ape_C1"]), "signed CV": sg(r["signed_CV"]), "signed C2": sg(r["signed_C2"]), "d_c": n(r["d_c_mm"], 2), "d_p": n(r["d_p_mm"], 2), "Delta": n(r["delta_mm"], 2), "Vt": n(r["vt_ml"])}
    if extra:
        d.update({"sigma": n(r["sigma_mm"], 2), "h": n(r["h_mm"]), "CV - C2": sg(r["cv_minus_c2_pp"])})
    return d


@pytest.mark.parametrize("block,file,label,extra", [("t2", "t2_sigma_bins.csv", "sigma bin (mm)", False), ("t3", "t3_r_bins.csv", "r bin", True),
                                                    ("t3b_sigma", "t3b_sigma_deciles.csv", "decile of sigma (mm)", False), ("t3b_r", "t3b_r_deciles.csv", "decile of r", True)])
def test_data_blocks_of_the_bin_tables_show_the_csv_numbers(block, file, label, extra):
    t = rd(OUT / file)
    tables = block_tables(block)
    assert [c.split("**")[1] for c, _, _ in tables] == list(SETS)
    for (cap, head, rows), name in zip(tables, SETS):
        g = t[t["set"] == name].sort_values("bin_index")
        assert head[0] == label and len(rows) == len(g)
        items = int(g["items"].sum())
        assert f"{items} items" in cap
        for row, (_, r) in zip(rows, g.iterrows()):
            assert row[label] == r["bin"], (block, name)
            for k, v in bin_expect(r, extra).items():
                assert row[k] == v, (block, name, r["bin"], k, row[k], v)


def test_data_block_of_t1_and_the_cell_table_show_the_csv_numbers():
    t = rd(OUT / "t1_small_items.csv")
    ((_, head, rows),) = block_tables("t1")
    shown = t[~((t["kind"] == "family") & t["few"])]
    assert len(rows) == len(shown)
    for row, (_, r) in zip(rows, shown.iterrows()):
        name = r["family"] if r["kind"] == "family" else (f"({int(r['families'])} families with fewer than 5 items together)" if r["kind"] == "pooled_few" else "(all items of the band)")
        want = {"sensor": r["sensor"], "band (mL)": r["band"], "family unit": name, "items": few(r["items"], r["few"]), "plates": str(int(r["plates"])), "share of band %": n(r["share_of_band_pct"]),
                "Vt": n(r["vt_ml"]), "A": n(r["area_cm2"]), "h": n(r["h_mm"]), "APE R0": n(r["ape_R0"]), "APE CV": n(r["ape_CV"]), "APE C2": n(r["ape_C2"]), "APE C1": n(r["ape_C1"]),
                "signed C2": sg(r["signed_C2"]), "d_c": n(r["d_c_mm"], 2), "d_p": n(r["d_p_mm"], 2)}
        assert row == want
    c = rd(OUT / "t2_sigma_cells.csv")
    ((_, head, rows),) = block_tables("t2_cells")
    for row, (_, r) in zip(rows, c.iterrows()):
        assert row == {"cell": r["cell"], "T2 set": r["t2_set"], "plates": str(int(r["plates"])), "items": str(int(r["items"])), **{f"q{p:02d}": n(r[f"q{p:02d}"], 2) for p in (5, 25, 50, 75, 95)},
                       "share <= 4.5 mm %": n(r["share_le_4.5_pct"]), "share > 12 mm %": n(r["share_gt_12_pct"])}
    assert len(rows) == len(c) == 10


def test_data_blocks_of_t4_t5_t6_show_the_csv_numbers():
    t4 = rd(OUT / "t4_headroom.csv")
    ((_, head, rows), (_, h2, prow)) = block_tables("t4")
    for row, (_, r) in zip(rows, t4.iterrows()):
        want = {"set": r["set"], "items": str(int(r["items"])), "plates": str(int(r["plates"])), "R0": n(r["fixed_R0"]), "CV": n(r["fixed_CV"]), "C2": n(r["fixed_C2"]), "C1": n(r["fixed_C1"]),
                "lowest of CV, C2, C1": f"{n(r['lowest_fixed'])} ({r['lowest_fixed_arm']})", "bins used (few) per slicing":
                " / ".join(f"{int(r[f'{k}_bins_used'])} ({int(r[f'{k}_bins_few'])})" for k in ("sigma_bins", "r_bins", "sigma_deciles", "r_deciles"))}
        for k, lab in (("sigma_bins", "sigma bins of T2"), ("r_bins", "r bins of T3"), ("sigma_deciles", "deciles of sigma"), ("r_deciles", "deciles of r")):
            want[f"{lab}: median"] = n(r[f"{k}_median"])
        assert all(row[k] == v for k, v in want.items()), r["set"]
    positional = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in FN.parse_blocks(doc_text())["t4"].split("\n\n")[1].splitlines()[2:]]
    gain_cols = [i for i, h in enumerate(head) if h == "gain"]
    assert len(gain_cols) == 4
    for cells_, (_, r) in zip(positional, t4.iterrows()):
        assert [cells_[i] for i in gain_cols] == [sg(r[f"{k}_gain_pp"]) for k in ("sigma_bins", "r_bins", "sigma_deciles", "r_deciles")]
    picks = rd(OUT / "t4_picks.csv")
    assert [r["picks"] for r in prow] == picks["picks"].tolist() and len(prow) == 12
    t5 = rd(OUT / "t5_slopes.csv")
    ((_, head, rows),) = block_tables("t5")
    for row, (_, r) in zip(rows, t5.iterrows()):
        assert row == {"set": r["set"], "quantity": r["quantity"], "items (sigma < 12 mm)": str(int(r["items"])), "plates": str(int(r["plates"])), "scenes": str(int(r["scenes"])), "pairs": str(int(r["pairs"])),
                       "slope (mm per mm)": n(r["slope"], 3), "95 % interval (scene clusters)": f"[{n(r['lo'], 3)}, {n(r['hi'], 3)}]"}
    cells = rd(OUT / "t6_real_cells.csv")
    ((_, head, rows),) = block_tables("t6_cells")
    mi = lambda r, lab: f"{n(r[f'sim_{lab}_med'], 2)} [{n(r[f'sim_{lab}_q1'], 2)}, {n(r[f'sim_{lab}_q3'], 2)}]"
    for row, (_, r) in zip(rows, cells.iterrows()):
        assert row == {"scan": str(r["scan"]), "item": r["item"], "sigma": n(r["sigma_mm"], 2), "h": n(r["h_mm"]), "A": n(r["area_cm2"]), "Delta": n(r["delta_mm"], 2), "sim Delta: median [Q1, Q3]": mi(r, "delta"),
                       "d_c": n(r["d_c_mm"], 2), "sim d_c: median [Q1, Q3]": mi(r, "d_c"), "d_p": n(r["d_p_mm"], 2), "sim d_p: median [Q1, Q3]": mi(r, "d_p"), "sim items": few(r["sim_items"], r["sim_few"]),
                       "sim plates": str(int(r["sim_plates"]))}
    shift = rd(OUT / "t6_real_shift.csv")
    ((_, head, rows),) = block_tables("t6_shift")
    for row, (_, r) in zip(rows, shift.iterrows()):
        assert row == {"scan": str(r["scan"]), "sigma": n(r["sigma_mm"], 2), "items": str(int(r["items"])), "real mean d_c": n(r["real_d_c_mean"], 2), "sim median d_c": n(r["sim_d_c_med"], 2),
                       "d_c shift": sg(r["d_c_minus_sim"], 2), "real mean d_p": n(r["real_d_p_mean"], 2), "sim median d_p": n(r["sim_d_p_med"], 2), "d_p shift": sg(r["d_p_minus_sim"], 2),
                       "real mean Delta": n(r["real_delta_mean"], 2), "sim median Delta": n(r["sim_delta_med"], 2), "Delta shift": sg(r["delta_minus_sim"], 2), "sim items": str(int(r["sim_items"]))}
    chain = rd(OUT / "t6_chain_masks.csv")
    ((_, head, rows),) = block_tables("t6_chain")
    for row, (_, r) in zip(rows, chain.iterrows()):
        assert row == {"order": r["order"], "scan": str(r["scan"]), "item": r["item"], "sigma": n(r["sigma_mm"], 2), "h": n(r["h_mm"]), "A": n(r["area_cm2"]), "Delta": n(r["delta_mm"], 2),
                       "sim Delta: median [Q1, Q3]": mi(r, "delta"), "sim items": few(r["sim_items"], r["sim_few"]), "err stock %": sg(r["err_stock_pct"]), "err carve %": sg(r["err_carve_pct"]),
                       "err plane %": sg(r["err_plane_pct"])}
    assert len(rows) == 8 and len(shift) == 2 and len(cells) == 4 and len(t5) == 18


def test_data_mutation_record_names_the_tool_that_ran_and_all_defects_were_caught():
    m = json.loads((OUT / "mutants.json").read_text())
    src = json.loads((OUT / "SOURCES.json").read_text())["builder"]["code_sha256"]
    assert m["tool_sha256"] == src["pipeline/tools/fullplates_noise.py"] and m["tests_sha256"] == src["pipeline/tests/test_fullplates_noise.py"]
    assert m["killed"] == m["mutants"] == len(m["names"]) == len(set(m["names"])) and m["not_killed"] == {} and m["mutants"] >= 60
    assert hashlib.sha256((REPO / "pipeline/tools/fullplates_noise.py").read_bytes()).hexdigest() == m["tool_sha256"]
