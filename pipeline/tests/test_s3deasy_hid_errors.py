"""tools.s3deasy_hid_errors on synthetic fit cells: the counts, the messages, the unaffected cells left out."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3deasy_hid_errors as HE  # noqa: E402


def cell(tmp_path, tag, scene, n_err, n_ok, fallback=False, vol=1.0):
    pv = {f"{i:06d}": {"hid_error": "IndexError('x')"} for i in range(n_err)} | {f"{100 + i:06d}": {"hid": {"x_ml": 0.0}} for i in range(n_ok)}
    d = tmp_path / tag
    d.mkdir(exist_ok=True)
    (d / f"{scene}.json").write_text(json.dumps({"per_view": pv, "arms": {"S_hid": {"n": n_ok, "fallback": fallback, "why": "x" if fallback else "", "volume_ml": vol}}}))


def test_counts_and_messages(tmp_path):
    cell(tmp_path, "T_ip", "s1", 2, 10)
    cell(tmp_path, "T_v3b", "s1", 3, 9)
    cell(tmp_path, "T_ip", "s2", 0, 12)                                # no error: left out of the list, counted in n_cells
    cell(tmp_path, "T_ip", "s3", 12, 0, fallback=True, vol=None)
    s = HE.summarize(tmp_path)
    assert s["n_cells"] == 4 and s["cells_with_error"] == 3 and s["views_with_error"] == 17 and s["scenes"] == ["s1", "s3"]
    assert s["messages"] == {"IndexError('x')": 17} and s["max_views_with_error_in_a_cell"] == 12 and s["min_views_aligned_in_an_affected_cell"] == 0
    assert s["cells_with_fallback"] == 1 and s["cells_without_s_hid_volume"] == 1
    out = tmp_path / "o.json"
    assert HE.main(["--fits", str(tmp_path), "--out", str(out)]) == 0 and json.loads(out.read_text())["cells_with_error"] == 3
