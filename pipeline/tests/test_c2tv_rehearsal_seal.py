"""pipeline/tools/c2tv_rehearsal_seal.py: the rehearsal seal is accepted by the sealed entry point it is made for (round trip on a synthetic tree), refuses the second sealed set and an existing output folder."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import c2_threevol as C2  # noqa: E402
from tools import c2tv_rehearsal_seal as K  # noqa: E402
from test_c2_threevol import DEV_RANGE, SEALED_RANGE, make_world  # noqa: E402


def test_the_rehearsal_seal_is_accepted_by_the_sealed_entry_point(tmp_path, monkeypatch):
    w = make_world(tmp_path, monkeypatch)
    (w.code / "COMMIT").write_text("c0ffee11\n")                                                                # the deployed tree's commit file, as the deploy writes it
    out = tmp_path / "rehearsal_sealed"
    assert K.main(["--root", str(w.root), "--name", "main", "--out", str(out)]) == 0
    seal = json.loads((out / "SEAL2.json").read_text())
    assert seal["scene_ids"] == sorted(DEV_RANGE) and seal["lists"]["main"]["n"] == 3 and seal["rehearsal"] is True and seal["commit"] == "c0ffee11"
    assert set(C2.REQUIRED_KEYS) <= set(seal) and len(seal["files"]) == len(w.seal["files"])
    ctx = C2.open_sealed(out / "SEAL2.json", w.root, "main", w.base, w.tv_base, "iphone_v2")                    # the verification of the module passes on the seal the tool wrote
    assert ctx.scenes == DEV_RANGE and ctx.n_files == len(seal["files"])
    (w.code / "pipeline" / "eval" / "a.py").write_text("x = 3\n")                                               # and fails as soon as the tree changes
    with pytest.raises(C2.SealRefused, match="does not verify"):
        C2.open_sealed(out / "SEAL2.json", w.root, "main", w.base, w.tv_base, "iphone_v2")


def test_the_commit_comes_from_the_option_or_the_code_trees_commit_file(tmp_path, monkeypatch):
    w = make_world(tmp_path, monkeypatch)
    (w.code / "COMMIT").write_text("c0ffee11\n")
    assert K.build(w.root, "main", tmp_path / "s0")["commit"] == "c0ffee11"
    (w.code / "COMMIT").unlink()
    assert K.build(w.root, "main", tmp_path / "s1")["commit"] == "unknown"                                       # no commit file: recorded as unknown (the sealed entry point then refuses it)
    (w.code / "COMMIT").write_text("c0ffee11\n")
    assert K.build(w.root, "main", tmp_path / "s2", "deadbeef00")["commit"] == "deadbeef00"


def test_an_existing_output_folder_the_second_sealed_set_and_unequal_lists_are_refused(tmp_path, monkeypatch):
    w = make_world(tmp_path, monkeypatch)
    (tmp_path / "taken").mkdir()
    with pytest.raises(SystemExit, match="exists"):
        K.build(w.root, "main", tmp_path / "taken")
    for bad in (tmp_path / "seal2" / "x", tmp_path / "confirm2cap" / "x"):
        with pytest.raises(K.P.ForbiddenScene, match="second sealed set"):
            K.build(w.root, "main", bad)
    assert K.main(["--root", str(w.root), "--name", "main", "--out", str(tmp_path / "seal2" / "y")]) == 2
    assert not (tmp_path / "seal2").exists()
    w2 = make_world(tmp_path / "w2", monkeypatch, scenes=SEALED_RANGE)
    assert K.main(["--root", str(w2.root), "--name", "main", "--out", str(tmp_path / "o2")]) == 2             # synthetic ids in the forbidden range: refused as the development replay refuses them
    assert not (tmp_path / "o2").exists()
    w3 = make_world(tmp_path / "w3", monkeypatch)
    (w3.root / "lists" / "T0.txt").write_text("val\t/x/s990000\n")
    with pytest.raises(SystemExit, match="same, non-empty, unrepeated scenes"):
        K.build(w3.root, "main", tmp_path / "o3")
    assert not (tmp_path / "o3").exists()
