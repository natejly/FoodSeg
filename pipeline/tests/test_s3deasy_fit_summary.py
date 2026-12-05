"""tools.s3deasy_fit_summary: the gates of the CPU fits before scoring (counts only)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3deasy_fit_summary as FS  # noqa: E402


def fit(scene="s1", tag="EASY_T0_ip_B_sam_stock", masks="sam", n_meshes=12, hid_error=False, fallback=None, leak=None, fuse_error=False):
    pv = {f"{i:06d}": {"extent_matched": 1.0} for i in range(n_meshes)}
    if hid_error:
        pv["000000"]["hid_error"] = "boom"
    if fuse_error:
        pv["000001"]["fuse_error"] = "boom"
    pv["999999"] = {"error": "no mesh"}
    h = {"volume_ml": 1.0}
    if fallback:
        h.update(fallback=True, why=fallback)
    return {"scene": scene, "celltag": tag, "masks": masks, "n_meshes": n_meshes, "per_view": pv, "arms": {"S_hid": h, "S_ext": {"volume_ml": 1.0 if n_meshes >= 3 else None}}, "seconds_total": 100.0,
            "leak": leak or {"guard": "on", "masks": masks, "violations": 0, "files_read": ["/x/views/sam__s1__i1__f000000.npz"]}}


def test_a_clean_set_of_cells_passes_and_counts_what_it_should():
    r = FS.summarise([fit("s1"), fit("s2", fallback="median residual 5.00 mm above 4 mm")], [], expect=2)
    assert r["ok"] and r["n_cells"] == 2 and r["views_without_mesh"] == 2 and r["hid_errors"] == 0 and r["meshes_per_cell"] == {"12": 2} and r["s_hid_fallbacks"] == {"median residual 5.00 mm above 4 mm": 1}


def test_every_gate_can_fail():
    assert not FS.summarise([fit("s1")], [], expect=2)["ok"]                                         # a cell is missing
    assert not FS.summarise([fit("s1", hid_error=True)], [], expect=1)["ok"]                         # an error in the completion of a view
    assert not FS.summarise([fit("s1")], [], expect=1, n_error_files=1)["ok"]                        # a cell crashed
    bad = FS.summarise([fit("s1", leak={"guard": "off", "masks": "sam", "violations": 0, "files_read": []})], [], expect=1)
    assert not bad["ok"] and bad["leak_receipts_bad"][0][0] == "EASY_T0_ip_B_sam_stock/s1"
    dirty = FS.summarise([fit("s1", leak={"guard": "on", "masks": "sam", "violations": 0, "files_read": ["/x/scans/s1/gt/masks/000001.png"]})], [], expect=1)
    assert not dirty["ok"]                                                                           # a listed file that the rules forbid, although no violation was recorded
    few = FS.summarise([fit("s1", n_meshes=2)], [], expect=1)
    assert few["ok"] and few["cells_below_3_meshes"] == [["EASY_T0_ip_B_sam_stock/s1", 2]] and few["arms_without_volume"] == {"S_ext": 1}     # an item with two meshes is counted, not an error
    o = {"celltag": "c", "scene": "s1", "volume_ml": 1.0, "leak": {"guard": "on", "masks": "oracle", "violations": 0, "files_read": ["/x/results/voldial/round1/r1_items.csv"]}}
    assert not FS.summarise([fit("s1")], [o], expect=1)["ok"]                                        # the oracle read a file outside its allowance


def test_the_cli_reads_the_directories(tmp_path):
    for sc in ("s1", "s2"):
        d = tmp_path / "fits" / "EASY_T0_ip_B_sam_stock"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{sc}.json").write_text(json.dumps(fit(sc)))
    (tmp_path / "fits" / "_errors").mkdir()
    assert FS.main(["--fits", str(tmp_path / "fits"), "--expect", "2", "--out", str(tmp_path / "o.json")]) == 0
    assert json.loads((tmp_path / "o.json").read_text())["n_cells"] == 2
    (tmp_path / "fits" / "_errors" / "x.json").write_text("{}")
    assert FS.main(["--fits", str(tmp_path / "fits"), "--expect", "2"]) == 1
