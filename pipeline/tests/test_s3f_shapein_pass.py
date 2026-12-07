"""Test of the summary of tools.s3f_shapein_pass (the validity rule of docs/S3D_FIT.md A4 item 4 over the meshes of the DEV scenes): counts of valid and invalid meshes, the same as views of the cells (4 cells per gt group, 2 per
sam group), the fewest valid views of any group, the shares that gates (a) and (b) test.  Hand-made rows; no data file, no mesh."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3f_shapein_pass as P  # noqa: E402


def rows():
    r = []
    for masks, scene, n, bad in (("gt", "s1", 10, [3, 4]), ("sam", "s1", 10, [3]), ("gt", "s2", 9, []), ("sam", "s2", 9, [])):
        for i in range(n):
            ok = i not in bad
            r.append({"file": f"{masks}__{scene}__f{i}.npz", "masks": masks, "scene": scene, "category": "bread", "frame": i, "key": f"{masks}{scene}{i}", "ratio": 1.0 if ok else 0.2, "valid": ok, "branch": "rescale" if i % 2 else "level"})
    return pd.DataFrame(r)


def test_the_summary_counts_meshes_and_views_per_the_cells_of_their_group():
    s = P.summary(rows())
    assert s["meshes"] == 38 and s["valid"] == 35 and s["invalid"] == 3 and s["groups"] == 4 and s["fewest_valid_views_in_a_group"] == 8       # gt s1: 8 valid of 10
    assert s["views_cell_x_view"] == 4 * 10 + 2 * 10 + 4 * 9 + 2 * 9 == 114 and s["invalid_views"] == 2 * 4 + 1 * 2 == 10 and s["share_invalid_views"] == pytest.approx(10 / 114)
    assert s["share_below_half_meshes"] == pytest.approx(3 / 38) and s["share_below_half_views"] == pytest.approx(10 / 114) and s["share_in_band_0_97_1_03_meshes"] == pytest.approx(35 / 38)
    assert s["ratio_median"] == 1.0 and s["branches"] == {"level": 20, "rescale": 18} and len(s["invalid_meshes"]) == 3 and s["invalid_meshes"][0] == ("gt__s1__f3.npz", "bread", 0.2)
    assert P.CELLS_PER_GROUP == {"gt": 4, "sam": 2}
