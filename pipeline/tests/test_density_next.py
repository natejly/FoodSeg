"""tools.density_next: one planted plate (two found items), D-plane rescales only the plane + shipped-rule item; the identity check fails on a wrong median."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import density_next as DN  # noqa: E402


def planted():
    items = pd.DataFrame({
        "root": ["val", "val"], "scene": ["s1", "s1"], "item": [1, 2], "is_row": [1, 1],
        "gate_path": ["plane", "plane"],
        "vol_R0": [100.0, 50.0], "mass_volume_ml": [150.0, 80.0],
        "mass_g": [100.0, 40.0], "kcal": [200.0, 100.0],
        "true_mass_g": [120.0, 60.0], "true_kcal": [250.0, 150.0], "mass_suspect": [0, 0],
    })
    plates = pd.DataFrame({"root": ["val"], "scene": ["s1"], "T": [400.0], "kcal_pop": [1]})
    loo = pd.DataFrame({
        "row_id": ["val|s1|1", "val|s1|2"], "mass_g": [100.0, 40.0], "kcal": [210.0, 120.0],
        "rule": ["shipped rule|table:without:a", "row:rice|step:a|n:3|table:without:b"],
    })
    return items, plates, loo


def test_dplane_rescales_only_plane_and_shipped_item():
    items, plates, loo = planted()
    kc, diag = DN.arm_kcal(items, loo)
    assert kc["CHAIN"].tolist() == [200.0, 100.0]
    # item 1: shipped rule + plane -> 200 * 150 / 100 = 300; item 2 is a row item (plane) -> untouched
    assert kc["D-plane"].tolist() == pytest.approx([300.0, 100.0])
    assert diag["plane_shipped"].tolist() == [True, False]
    # D-row takes the loo kcal for the row item only; D-dens uses the exact mass
    assert kc["D-row"].tolist() == pytest.approx([200.0, 120.0])
    assert kc["D-dens"].tolist() == pytest.approx([240.0, 150.0])
    _, e = DN.plate_errors(items, plates, kc["D-plane"])
    assert e[0] == pytest.approx(0.0)  # (300 + 100) / 400 = 1
    _, e0 = DN.plate_errors(items, plates, kc["CHAIN"])
    assert e0[0] == pytest.approx(25.0)  # 300 / 400


def test_dplane_leaves_carve_shipped_item_alone():
    items, plates, loo = planted()
    items.loc[0, "gate_path"] = "carve"
    kc, _ = DN.arm_kcal(items, loo)
    assert kc["D-plane"].tolist() == pytest.approx([200.0, 100.0])


def test_identity_check_passes_on_right_median_and_fails_on_wrong_one():
    items, plates, _ = planted()
    ok = DN.identity_check(items, plates, expected=25.0)
    assert ok["ok"] and ok["n_plates"] == 1 and ok["median"] == pytest.approx(25.0)
    bad = DN.identity_check(items, plates, expected=26.2865367619)
    assert not bad["ok"]


def test_check_mode_exits_nonzero_on_wrong_median(tmp_path):
    items, plates, loo = planted()
    for rel, df in ((DN.ITEMS, items), (DN.PLATES, plates), (DN.PRICED_LOO, loo), (DN.PRICED_V2, loo)):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(p, index=False)
    ro = pd.DataFrame([{"line": "v2", "volume": "R0", "subset": "all", "n_items": 2, "n_scenes": 1, "quantity": "plate_kcal", "what": "own",
                        "point": 25.0, "lo": 25.0, "hi": 25.0, "p": np.nan}])
    (tmp_path / DN.READOUT).write_text(ro.to_csv(index=False))
    assert DN.main(["--check", "--root", str(tmp_path), "--expect", "25.0"]) == 0
    assert DN.main(["--check", "--root", str(tmp_path)]) == 1
