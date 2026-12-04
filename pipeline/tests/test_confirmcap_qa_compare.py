from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import confirmcap_qa_compare as K  # noqa: E402

TOL = {"rel": 1e-12, "abs": 1e-12}


def _rec(sid, ok=True, ident_ok=True, reasons=(), tol=None, exact=True, shared=1.0, stock_ok=True):
    ch = {"files_t2": {"ok": True, "problems": []}, "shared_frames": {"ok": True, "lum": shared},
          "pose_identity": {"ok": ident_ok, "problems": [] if ident_ok else ["x"], **({"exact": exact, "tolerance": tol} if tol else {})},
          "sensor_identity": {"ok": ident_ok, "problems": [] if ident_ok else ["y"], **({"exact": exact, "tolerance": tol} if tol else {})}}
    r = {"sid": sid, "ok": ok, "stock_ok": stock_ok, "t2_ok": ok, "reasons": list(reasons), "checks": ch}
    if tol:
        r.update({"identity_tolerance": tol, "identity_exact": exact})
    return r


def test_only_identity_verdicts_may_change():
    old = {"s1": _rec("s1"), "s2": _rec("s2", ok=False, ident_ok=False, reasons=["pose_identity: x", "sensor_identity: y"]), "s3": _rec("s3", ok=False, reasons=["qa_gate_t2: z"])}
    new = {"s1": _rec("s1", tol=TOL), "s2": _rec("s2", tol=TOL, exact=False), "s3": _rec("s3", ok=False, reasons=["qa_gate_t2: z"], tol=TOL)}
    r = K.compare(old, new)
    assert r["consistent"] and r["not_ok_to_ok"] == ["s2"] and r["not_ok_to_ok_identity_reasons_only"] == ["s2"] and r["still_not_ok"] == ["s3"] and r["unchanged_ok"] == 1
    # any other check that changed, an ok scene that is no longer ok / exact, a scene with a non-identity reason that flipped: inconsistent
    bad = dict(new, s1=_rec("s1", tol=TOL, shared=1.1))
    assert K.compare(old, bad)["other_check_differences"] == {"s1": ["shared_frames"]} and not K.compare(old, bad)["consistent"]
    assert not K.compare(old, dict(new, s1=_rec("s1", ok=False, ident_ok=False, tol=TOL)))["consistent"]
    assert not K.compare(old, dict(new, s1=_rec("s1", tol=TOL, exact=False)))["consistent"]
    assert not K.compare(old, dict(new, s3=_rec("s3", tol=TOL)))["consistent"]
    assert not K.compare(old, {k: v for k, v in new.items() if k != "s3"})["consistent"]


def test_cli(tmp_path):
    o, n = tmp_path / "o", tmp_path / "n"
    o.mkdir(); n.mkdir()
    (o / "s1.json").write_text(json.dumps(_rec("s1")))
    (n / "s1.json").write_text(json.dumps(_rec("s1", tol=TOL)))
    assert K.main(["--old", str(o), "--new", str(n), "--out", str(tmp_path / "r.json")]) == 0
    assert json.loads((tmp_path / "r.json").read_text())["consistent"] is True
