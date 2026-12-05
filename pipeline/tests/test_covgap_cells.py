"""Tests of the E-sim inputs of the coverage-gap track (eval.covgap_cells, eval.covgap_sim_prep, tools.covgap_gate_sim) on synthetic scans, and the consistency of the committed inputs."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eval import covgap_cells as CC
from eval import covgap_sim_prep as PREP
from eval import covgap_subset as CS
from eval import voldial_common as VC
from tools import covgap_gate_sim as GS

ROOT = Path(__file__).resolve().parents[2]


def pose(az_deg: float, centre, r=0.15, h=0.3) -> list:
    """ARKit camera-to-world looking at `centre` from azimuth az (counter-clockwise from above: u0 = +X, v0 = -Z)."""
    t = np.radians(az_deg)
    c = np.asarray(centre, float) + np.array([r * np.cos(t), h, -r * np.sin(t)])
    f = np.asarray(centre, float) - c
    f /= np.linalg.norm(f)
    z = -f                                                  # ARKit camera z axis points backwards
    x = np.cross([0, 1, 0], z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = x, y, z, c
    return T.tolist()


def make_scan(d: Path, scene: str, azs, centre=(0.3, -0.5, -0.2), gt_map=None) -> None:
    d.mkdir(parents=True)
    rows = [{"index": i, "timestamp": float(i), "trackingState": "normal", "transform": pose(a, centre), "imageWidth": 8, "imageHeight": 6, "depthWidth": 4, "depthHeight": 3} for i, a in enumerate(azs)]
    (d / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (d / "meta.json").write_text(json.dumps({"savedFrames": len(rows), "device": "synthetic"}))
    gt = {"scene_id": scene, "items": [{"id": 1, "bbox_arkit": [[centre[0] - 0.04, centre[1] - 0.03, centre[2] - 0.04], [centre[0] + 0.04, centre[1] + 0.03, centre[2] + 0.04]]}]}
    if gt_map is not None:
        gt["gt_frame_map"] = gt_map
    (d / "gt.json").write_text(json.dumps(gt))
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
        (d / sub).mkdir()
        (d / sub / "marker.txt").write_text(sub)


def fake_world(tmp_path: Path, scenes=("s998000", "s998001")):
    """A mirror (frames.jsonl, gt.json, meta.json only) and a source tree with the same files and the per-frame directories, a scans table, and the sids list."""
    mirror, scans = tmp_path / "mirror", []
    azs = np.arange(24) * 15.0 + 7.0
    for sc in scenes:
        for sensor, rel in (("ip", f"gen/scans/{sc}"), ("v3b", f"var/v3b_nom/stock/{sc}")):
            make_scan(mirror / rel, sc, azs, gt_map=list(range(24)) if sensor == "v3b" else None)
            scans.append({"scene": sc, "scan_dir": CC.SCAN_PREFIX + rel, "capture": "T0", "sensor": sensor, "split": "DEV", "category": "apple", "object": "o"})
    return mirror, scans


def test_manifest_and_cells_on_synthetic_scans(tmp_path):
    mirror, scans = fake_world(tmp_path)
    rows = CC.manifest_rows(mirror, scans, ["s998000", "s998001"], "/sub")
    assert len(rows) == 2 * 2 * 21
    r = next(r for r in rows if r["sensor"] == "ip" and r["scene"] == "s998000" and r["gap_deg"] == 150 and r["placement"] == 2)
    assert r["subset_dir"] == "/sub/g150_p2/ip/s998000" and r["src_dir"].endswith("gen/scans/s998000")
    frames = CS.read_rows(mirror / "gen/scans/s998000/frames.jsonl")
    rec = CS.subset(frames, 150, 2, 90.0, CS.item_centre_from_gt(json.loads((mirror / "gen/scans/s998000/gt.json").read_text())))
    assert [int(x) for x in r["kept"].split(",")] == rec["kept"] and int(r["n_kept"]) == rec["n_kept"]
    assert r["src_frames_sha256"] == CS.sha256_file(mirror / "gen/scans/s998000/frames.jsonl")
    g0 = [r for r in rows if r["gap_deg"] == 0]
    assert len(g0) == 4 and all(int(r["n_kept"]) == 24 for r in g0)
    cells = CC.cells_from(rows)
    assert len(cells) == 84 + 2 * 2 * 5 and sum(1 for c in cells if c.rung == "NP") == 20
    assert all(c.masks == "gt" and c.split == "DEV" and c.budget is False and c.knob == "stock" and c.capture == "T0" for c in cells)
    assert len({(c.celltag, c.scene) for c in cells}) == len(cells)
    assert all(Path(c.scan_dir).name == c.scene for c in cells)
    assert CC.celltag("v3b", "NP", 150, 2) == "COV_T0_v3b_NP_gt_stock_g150_p2"
    with pytest.raises(PermissionError):
        CC.manifest_rows(mirror, [{**scans[0], "scene": "s996500"}], ["s996500"], "/sub")


def test_prep_builds_idempotently_and_refuses_changed_inputs(tmp_path, capsys):
    mirror, scans = fake_world(tmp_path, scenes=("s998000",))              # the mirror holds complete scan directories here, so it doubles as the source tree
    rows = CC.manifest_rows(mirror, scans, ["s998000"], str(tmp_path / "sub"))
    for r in rows:
        r["src_dir"] = str(mirror / r["src_dir"][len(CC.SCAN_PREFIX):])
    man, cells = tmp_path / "subsets.tsv", tmp_path / "cells.tsv"
    CC.write_tsv(man, rows, CC.MANIFEST_COLS)
    want = [r for r in rows if int(r["gap_deg"]) == 150]
    VC.write_cells(cells, [VC.Cell("t", "COV", r["subset_dir"], "T0", r["sensor"], "B", "gt", "-", "stock", False, "DEV") for r in want])
    assert PREP.main(["--manifest", str(man), "--cells", str(cells), "--sub-root", str(tmp_path / "sub")]) == 0
    dirs = sorted({r["subset_dir"] for r in want})
    assert len(dirs) == 2 * 4 and all((Path(d) / CS.MARK).is_file() for d in dirs)
    assert not (tmp_path / "sub" / "g060_p0").exists()                                      # only what the cells point at
    d = Path(dirs[0])
    n_kept = int(next(r for r in rows if r["subset_dir"] == str(d))["n_kept"])
    assert (d / "frames.jsonl").read_text().count("\n") == n_kept
    assert (d / "rgb").is_symlink() and (d / "rgb" / "marker.txt").read_text() == "rgb"
    gt = json.loads((d / "gt.json").read_text())
    assert gt["views_subset"]["n"] == n_kept and len(gt["gt_frame_map"]) == n_kept and gt["depth_sensor"]["source_scan"].endswith("s998000")
    before = (d / CS.MARK).stat().st_mtime_ns
    assert PREP.main(["--manifest", str(man), "--cells", str(cells)]) == 0               # idempotent: nothing rebuilt
    assert (d / CS.MARK).stat().st_mtime_ns == before
    # a source whose frames changed is refused (sha256), a kept list that differs from the manifest is refused
    src_frames = Path(want[0]["src_dir"]) / "frames.jsonl"
    txt = src_frames.read_text()
    src_frames.write_text(txt.replace('"trackingState": "normal"', '"trackingState":  "normal"', 1))
    capsys.readouterr()
    assert PREP.main(["--manifest", str(man), "--cells", str(cells)]) == 1
    assert "sha256" in capsys.readouterr().out
    src_frames.write_text(txt)
    bad = [dict(r) for r in rows]
    for r in bad:
        if r["subset_dir"] == str(d):
            r["kept"] = "0,1,2"
    CC.write_tsv(man, bad, CC.MANIFEST_COLS)
    assert PREP.main(["--manifest", str(man), "--cells", str(cells)]) == 1
    assert "differ from the manifest" in capsys.readouterr().out
    # cells pointing at a directory that is not in the manifest are refused
    VC.write_cells(cells, [VC.Cell("t", "COV", str(tmp_path / "sub/nowhere/s998000"), "T0", "ip", "B", "gt", "-", "stock", False, "DEV")])
    assert PREP.main(["--manifest", str(man), "--cells", str(cells)]) == 1
    assert "not in the manifest" in capsys.readouterr().out
    # a sealed scene and a destination outside --sub-root are refused before anything is read or written
    sealed = [dict(rows[0], scene="s996500", subset_dir=str(tmp_path / "sub/g150_p0/ip/s996500"))]
    CC.write_tsv(man, sealed, CC.MANIFEST_COLS)
    assert PREP.main(["--manifest", str(man)]) == 1 and "sealed" in capsys.readouterr().out
    outside = [dict(rows[0], subset_dir=str(tmp_path / "elsewhere/s998000"))]
    CC.write_tsv(man, outside, CC.MANIFEST_COLS)
    assert PREP.main(["--manifest", str(man), "--sub-root", str(tmp_path / "sub")]) == 1 and not (tmp_path / "elsewhere").exists()
    assert PREP.sealed_scene("s996000") and PREP.sealed_scene("s997999") and not PREP.sealed_scene("s995999") and not PREP.sealed_scene("s998000") and not PREP.sealed_scene("s99799")


def _items(rows):
    cols = ["celltag", "scene", "sensor", "rung", "item_id", "v_stock", "v_carve", "v_plane", "gate_why", "gate_used", "n_frames"]
    d = pd.DataFrame(rows, columns=cols)
    d["true_vol_ml"], d["touch"], d["gt_id"], d["scored"], d["n_gt"] = 100.0, 0.0, 1, True, 1
    return d


def test_gate_b_compare():
    r1 = pd.DataFrame([{"scene": s, "sensor": se, "rung": ru, "item_id": 1, "capture": "T0", "masks": "gt", "knob": "stock", "v_stock": 100.0 + i, "v_carve": 100.0 + i, "v_plane": 90.0 + i,
                        "gate_why": "24 views, azimuth gap 45 deg, sigma 2.7 mm", "n_frames": 24, "true_vol_ml": 100.0, "touch": 0.0, "gt_id": 1, "scored": True, "n_gt": 1} for i, (s, se, ru) in enumerate([("s1", "ip", "B"), ("s1", "v3b", "B"), ("s1", "ip", "NP"), ("s1", "v3b", "NP")])])
    mk = lambda s, se, ru, d=0.0, nan=False: [f"COV_T0_{se}_{ru}_gt_stock_g000_p0", s, se, ru, 1, np.nan if nan else 100.0 + {"ip|B": 0, "v3b|B": 1, "ip|NP": 2, "v3b|NP": 3}[f"{se}|{ru}"] + d,  # noqa: E731
                                                  100.0 + {"ip|B": 0, "v3b|B": 1, "ip|NP": 2, "v3b|NP": 3}[f"{se}|{ru}"], 90.0 + {"ip|B": 0, "v3b|B": 1, "ip|NP": 2, "v3b|NP": 3}[f"{se}|{ru}"],
                                                  "24 views, azimuth gap 45 deg, sigma 2.7 mm", True, 24]
    ok = _items([mk("s1", "ip", "B"), mk("s1", "v3b", "B"), mk("s1", "ip", "NP"), mk("s1", "v3b", "NP")])
    assert GS.compare(ok, r1, expected_rows=4)["status"] == "PASS"
    assert GS.compare(ok, r1, expected_rows=16)["status"] == "STOP"                                # a row missing
    off = _items([mk("s1", "ip", "B", d=2e-6), mk("s1", "v3b", "B"), mk("s1", "ip", "NP"), mk("s1", "v3b", "NP")])
    assert GS.compare(off, r1, expected_rows=4)["status"] == "STOP"
    near = _items([mk("s1", "ip", "B", d=5e-7), mk("s1", "v3b", "B"), mk("s1", "ip", "NP"), mk("s1", "v3b", "NP")])
    assert GS.compare(near, r1, expected_rows=4)["status"] == "PASS"
    nan = _items([mk("s1", "ip", "B", nan=True), mk("s1", "v3b", "B"), mk("s1", "ip", "NP"), mk("s1", "v3b", "NP")])
    assert GS.compare(nan, r1, expected_rows=4)["status"] == "STOP"                                # NaN against a number
    smoke = _items([mk("s1", "ip", "B"), mk("s1", "v3b", "B"), mk("s1", "ip", "NP"), mk("s1", "v3b", "NP"), ["COV_T0_ip_B_gt_stock_g150_p2", "s1", "ip", "B", 1, 50.0, 50.0, 40.0, "9 views < 8", False, 9]])
    res = GS.compare(smoke, r1, expected_rows=4)
    assert res["status"] == "PASS" and len(res["smoke"]) == 1 and res["smoke"][0]["n_frames"] == 9
    bad_truth = ok.copy()
    bad_truth.loc[0, "true_vol_ml"] = 100.5                                                      # the ground truth of a row differs from round 1: STOP
    assert GS.compare(bad_truth, r1, expected_rows=4)["status"] == "STOP"
    bad_scored = ok.copy()
    bad_scored.loc[1, "scored"] = False
    assert GS.compare(bad_scored, r1, expected_rows=4)["status"] == "STOP"
    bad_gt = ok.copy()
    bad_gt.loc[2, "gt_id"] = 2
    assert GS.compare(bad_gt, r1, expected_rows=4)["status"] == "STOP"
    assert GS.parse_tag("COV_T0_ip_B_gt_stock_g000_p0") == {"sensor": "ip", "rung": "B", "gap_deg": 0, "placement": 0}


def test_committed_inputs_are_consistent():
    d = ROOT / "results/covgap/sim/inputs"
    man = list(csv.DictReader(open(d / "subsets.tsv"), delimiter="\t"))
    esim, gate, smoke, batch = (VC.read_cells(d / f) for f in ("cells_esim.tsv", "cells_gate.tsv", "cells_smoke.tsv", "cells_gate_batch.tsv"))
    assert (len(man), len(esim), len(gate), len(smoke), len(batch)) == (1932, 2392, 16, 20, 36)
    sids = {ln.strip() for ln in (ROOT / "results/voldial/round1/inputs/dev_sids.txt").read_text().splitlines() if ln.strip()}
    assert len(sids) == 46
    dev = CC.dev_split(ROOT / "results/voldial/easy_split_v2.tsv")["dev"]
    cells = esim + gate + smoke
    assert {c.scene for c in cells} == sids and sids <= set(dev) and all(c.split == "DEV" for c in cells)
    assert not any(VC.forbidden_scene(c.scene) for c in cells)
    dirs = {r["subset_dir"] for r in man}
    assert all(c.scan_dir in dirs for c in cells)
    assert {c.celltag for c in gate} <= {c.celltag for c in esim} and {c.celltag for c in smoke} <= {c.celltag for c in esim}
    for r in man:
        kept = [int(x) for x in r["kept"].split(",")] if r["kept"] else []
        assert len(kept) == int(r["n_kept"]) and kept == sorted(set(kept)) and all(0 <= k < 24 for k in kept)
        if int(r["gap_deg"]) == 0:
            assert len(kept) == 24
        else:
            assert int(r["placement"]) in range(4) and float(r["actual_gap_deg"]) >= float(r["gap_deg"]) - 1e-9
    chk = json.loads((d / "dry_check.json").read_text())
    assert chk["ok"] is True and chk["counts"]["cells_esim"] == 2392
