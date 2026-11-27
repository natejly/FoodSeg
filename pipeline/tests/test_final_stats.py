"""eval.final_stats on a tiny synthetic fixture: MF3D-like set, analytic shapes, synth rungs."""
import csv
import json

import numpy as np

from eval import final_stats as FS


def _mk(tmp_path):
    out, sc = tmp_path / "out", tmp_path / "scans"
    keys = [f"cat__{i}" for i in range(8)]
    for k in keys:
        d = sc / "orbit" / k
        d.mkdir(parents=True)
        (d / "gt.json").write_text(json.dumps({"watertight": True, "mesh_vol": 100.0, "vol_gt": 100.0}))
    (tmp_path / "keys_mf3d_heldout.txt").write_text(",".join(keys[:4]))
    bias = {"F": 1.02, "P": 1.10, "A": 1.05, "L": 1.20}
    for c, b in bias.items():
        for i, k in enumerate(keys):
            f = out / "mf3d" / c / "A/orbit" / f"{k}.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            item = {"volume_envelope_ml": 90, "volume_ml": 100 * b + i, "support_local": {"status": "fallback:x" if i == 0 else "ok"}}
            res = {"items": [item], "support": {"pose_correct": {"refine": {"mode": "refine" if c in "FA" else "off"}}, "dish_surface": {"status": "ok"}} if c == "F" else {}}
            f.write_text(json.dumps({"result": res, "seconds": 10.0 + i}))
    for s in ("2", "5c"):
        for i in range(3):
            f = out / f"analytic_{s}" / "res" / f"shape{i}_s{s}.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"key": f"shape{i}", "truth_ml": 50.0, **{c: {"vol": 50 * b + i} for c, b in (("F", 1.01), ("P", 1.05), ("L", 1.1))}}))
    rows = []
    for sc_i in range(4):
        for iid in (1, 2):
            rows.append({"scene": f"s{sc_i}", "id": iid, "ds": "v4", "source": "nv3d" if iid == 1 else "procedural_piece", "container": "bowl" if sc_i % 2 else "plate",
                         "stacked": str(iid == 2), "gt": 40.0 + 10 * sc_i})
    with open(tmp_path / "items.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for rg, b in (("R0", 1.3), ("R1", 1.25), ("R1b", 1.2), ("R2", 1.1), ("R3", 1.05), ("R2sam", 1.12)):
        for sc_i in range(4):
            f = out / "synth_v4" / rg / f"s{sc_i}.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            items = [{"id": iid, "gt_id": iid, "volume_ml": (40.0 + 10 * sc_i) * (b + 0.01 * iid), "volume_envelope_ml": 30.0, "support_local": None} for iid in (1, 2)]
            f.write_text(json.dumps({"scene": f"s{sc_i}", "seconds": 5.0, "refine": {"mode": "refine"}, "dish_surface": None, "items": items}))
    return out, sc, tmp_path


def test_final_stats(tmp_path):
    out, sc, t = _mk(tmp_path)
    FS.main([str(out), str(t / "csv"), "--scans", f"mf3d={sc}", "--items", str(t / "items.csv")])
    rows = list(csv.DictReader(open(t / "csv/stats.csv")))
    g = lambda s, sub, c: next(r for r in rows if r["set"] == s and r["subset"] == sub and r["cfg"] == c)       # noqa: E731
    f = g("mf3d", "MF3D held-out 63", "F")
    assert f["n"] == "4" and abs(float(f["med_ape"]) - 3.5) < 1e-6          # signed 2..5 %, median 3.5
    assert float(f["d_P"]) < 0 and float(f["d_L_hi"]) < 0 and float(f["refine_accept"]) == 1.0 and float(f["dish_rate"]) == 1.0
    assert abs(float(f["s_fallback"]) - 0.25) < 1e-9 and float(f["seconds"]) == 11.5
    assert g("mf3d", "MF3D watertight 125", "F")["n"] == "8"
    assert float(g("analytic_5c", "S18", "F")["d_P"]) < 0
    r2, r0 = g("synth v4", "all", "R2"), g("synth v4", "all", "R0")
    assert r2["n"] == "8" and float(r2["d_R0"]) < 0 and float(r2["d_prev"]) < 0 and r0["n"] == "8" and r0["d_prev"] == ""
    assert g("synth v4", "isolated", "R3")["n"] == "4"
    assert g("synth v4 (R2 vs SAM masks)", "all", "R2sam")["d_R2"] != ""
    assert "### mf3d / MF3D held-out 63" in (t / "csv/stats.md").read_text()
