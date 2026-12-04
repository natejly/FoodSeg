from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import confirmcap_identity_candidate as K  # noqa: E402


def _sm():
    ok = {"in_both_list": True, "recipe": "v1"}
    return {"inputs_digest": "d", "scenes": {"s1": ok, "s2": dict(ok, recipe="v2"), "s3": dict(ok, in_both_list=False, recipe="v2"), "s4": dict(ok, in_both_list=False, recipe="v2"), "s5": dict(ok, in_both_list=False, recipe="v2"),
                                            "s6": dict(ok, in_both_list=False, recipe="v2"), "s7": dict(ok, in_both_list=False)},
            "failures": {"s3": ["sensor_identity: gt.json 'pose_noise' differs from the stock capture"],
                         "s4": ["pose_identity: exported poses of the shared frames differ (max 1e-16)", "sensor_identity: gt.json 'pose_noise' differs from the stock capture"],
                         "s5": ["sensor_identity: gt.json 'pose_noise' differs from the stock capture", "qa_gate_t2: synth.qa_gate on the T2 scan: ['E2_near_plane']"],
                         "s6": ["sensor_identity: gt.json 'pose_noise' differs from the stock capture"],
                         "s7": ["qa_gate_t2: synth.qa_gate on the T2 scan: ['E2_near_plane']"]}}


def _diag(abs_=1e-16, rel=4e-16, frames=2e-16):
    d = {"gt_keys_differ": {"pose_noise": {"max_abs": abs_, "max_rel": rel, "non_numeric": []}}, "frames_shared_max_abs": frames, "frames_nonnumeric": []}
    return {"scenes": {"s3": d, "s4": d, "s5": d, "s6": dict(d, gt_keys_differ={"pose_noise": {"max_abs": 1e-3, "max_rel": 0.1, "non_numeric": []}}), "s7": d}}


def test_candidate_adds_only_roundoff_identity_failures():
    r = K.candidate(_sm(), _diag())
    assert r["identity_roundoff_only"] == ["s3", "s4"] and r["candidate"] == ["s1", "s2", "s3", "s4"] and r["n_primary"] == 2 and r["n_candidate"] == 4
    assert r["e2_plus_identity_roundoff"] == ["s5"]                       # still fails E2: never in the candidate list
    assert r["candidate_by_recipe"] == {"v1": 1, "v2": 3} and r["primary_by_recipe"] == {"v1": 1, "v2": 1}
    assert "s6" not in r["candidate"]                                    # a real (non round-off) difference stays out
    assert K.reason_class("qa_gate_t2: synth.qa_gate on the T2 scan: ['E2_near_plane', 'F3_depth_vs_clean']") == "other"
    assert K.candidate(_sm(), _diag(frames=1e-6))["identity_roundoff_only"] == []


def test_cli_writes_files(tmp_path):
    s, d = tmp_path / "s.json", tmp_path / "d.json"
    s.write_text(json.dumps(_sm()))
    d.write_text(json.dumps(_diag()))
    e = tmp_path / "e.txt"
    e.write_text("s7\t26\n")
    assert K.main(["--summary", str(s), "--diag", str(d), "--e2only", str(e), "--out", str(tmp_path / "o")]) == 0
    assert (tmp_path / "o" / "identity_ulp_candidate.txt").read_text() == "s1\ns2\ns3\ns4\n"
    assert json.loads((tmp_path / "o" / "identity_ulp_candidate.json").read_text())["n_e2only_if_tolerated"] == 2
