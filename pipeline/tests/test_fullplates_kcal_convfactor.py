"""Toy tests of the conversion-factor tool of docs/FULL_PLATES_KCAL.md (stage 5): hand-made kept items with factors that can be checked by eye, one deliberate edge per test.  The tool's numbers on the
committed data are checked independently in test_fullplates_kcal_data.py."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from tools import fullplates_kcal_convfactor as T


def kept(rows):
    return pd.DataFrame(rows, columns=["root", "kcal", "v_stock", "mass_volume_ml", "gate_path"])


def test_factor_percentiles_shares_and_the_items_that_have_no_factor():
    k = kept([("r", 10.0, 100.0, 100.0, "carve"), ("r", 10.0, 100.0, 100.0, "carve"), ("r", 10.0, 100.0, 100.0, "carve"), ("r", 10.0, 50.0, 64.0, "carve"),
              ("r", 10.0, 100.0, 150.0, "plane"), ("r", 10.0, 100.0, 120.0, "plane"),
              ("r", np.nan, 100.0, 300.0, "plane"),            # no price: not in the population
              ("r", 10.0, 0.0, 80.0, "plane"),                # a price but a reported volume that is not above 0: no factor, counted apart
              ("r", 10.0, -3.0, 80.0, "carve")])
    s = T.factor_stats(k)
    assert (s["n_kept"], s["n_priced"], s["n_with_factor"], s["n_priced_without_factor"]) == (9, 8, 6, 2)
    c, p = s["paths"]["carve"], s["paths"]["plane"]
    assert (c["n"], p["n"]) == (4, 2) and c["share"] == pytest.approx(4 / 6) and p["share"] == pytest.approx(2 / 6)
    # carve factors 1, 1, 1, 1.28: median 1; linear interpolation: the 90th percentile sits at position 2.7 of 0..3, i.e. 1 + 0.7 * 0.28
    assert c["median"] == 1.0 and c["p10"] == 1.0 and c["p90"] == pytest.approx(1.0 + 0.7 * 0.28) and (c["min"], c["max"]) == (1.0, pytest.approx(1.28))
    # plane factors 1.5 and 1.2: median 1.35, 10th percentile 1.2 + 0.1 * 0.3, 90th 1.2 + 0.9 * 0.3
    assert p["median"] == pytest.approx(1.35) and p["p10"] == pytest.approx(1.23) and p["p90"] == pytest.approx(1.47)


def test_an_empty_path_is_reported_without_a_number_and_an_unknown_path_is_an_error():
    s = T.factor_stats(kept([("r", 10.0, 100.0, 100.0, "carve")]))
    assert s["paths"]["plane"]["n"] == 0 and np.isnan(s["paths"]["plane"]["median"]) and s["paths"]["plane"]["share"] == 0.0
    with pytest.raises(ValueError):
        T.factor_stats(kept([("r", 10.0, 100.0, 100.0, "sideways")]))
    with pytest.raises(KeyError):
        T.factor_stats(pd.DataFrame({"kcal": [1.0]}))


def test_the_table_has_one_row_per_cell_and_no_arm_name():
    rec = {"rows": [{"step": "fit", "step_label": "order step 1", "root": "val", **T.factor_stats(kept([("val", 10.0, 100.0, 128.0, "carve"), ("val", 10.0, 100.0, 150.0, "plane")]))},
                    {"step": "all", "step_label": T.STEPS[1][2], "root": "main", **T.factor_stats(kept([("main", 10.0, 100.0, 100.0, "carve")]))}]}
    text = T.render(rec)
    lines = [x for x in text.split("\n") if x.startswith("|")]
    assert len(lines) == 2 + 2 and text.startswith(T.OPEN) and text.endswith(T.CLOSE)
    assert "1.280 [1.280, 1.280]" in text and "1.500 [1.500, 1.500]" in text and "1 (50.0 %)" in text and "n.a." in text
    assert "order step 2" in lines[3] and "sixth use" not in lines[3]                    # the long label is in the caption, the row carries the short one
    for arm in ("R0", "C1", "C2", "T2"):
        assert arm not in text


def test_paste_replaces_exactly_one_region_and_nothing_else():
    block = T.OPEN + "NEW\n" + T.CLOSE
    doc = "intro\n" + T.OPEN + "OLD\n" + T.CLOSE + "<!-- block: x -->\nkeep\n<!-- end: x -->\ntail\n"
    new = T.paste(doc, block)
    assert "OLD" not in new and "NEW" in new and new.startswith("intro\n") and new.endswith("<!-- block: x -->\nkeep\n<!-- end: x -->\ntail\n")
    assert T.paste(new, block) == new                                                   # idempotent
    for bad in ("no region\n", doc + T.OPEN + "second\n" + T.CLOSE):
        with pytest.raises(ValueError):
            T.paste(bad, block)


def test_build_reads_the_committed_derived_tables_of_a_directory(tmp_path):
    cols = ["root", "scene", "kcal", "v_stock", "mass_volume_ml", "gate_path"]
    fit = pd.DataFrame([("val", "a", 1.0, 10.0, 10.0, "carve"), ("main", "b", 1.0, 10.0, 12.8, "carve"), ("v3b_nom", "c", 1.0, 10.0, 15.0, "plane")], columns=cols)
    hold = pd.DataFrame([("main", "d", 1.0, 10.0, 10.0, "plane"), ("v3b_nom", "e", 1.0, 10.0, 10.0, "carve")], columns=cols)
    fit.to_csv(tmp_path / "kept_fit.csv.gz", index=False)
    hold.to_csv(tmp_path / "kept_holdplates.csv.gz", index=False)
    rec = T.build(tmp_path)
    assert [(r["step"], r["root"], r["n_with_factor"]) for r in rec["rows"]] == [("fit", "val", 1), ("fit", "main", 1), ("fit", "v3b_nom", 1), ("all", "main", 2), ("all", "v3b_nom", 2)]
    assert set(rec["inputs_sha256"]) == {"kept_fit.csv.gz", "kept_holdplates.csv.gz"}
    assert T.build(tmp_path, with_hold=False)["rows"][-1]["step"] == "fit"            # without the hold file order step 2 is not computed
    json.dumps(rec)                                                                      # the record is JSON-serialisable
